import time
import json
import requests
import base64
from uuid import uuid4
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.serialization import load_pem_private_key
import argparse
import sys
import csv

# --- Configuration ---

PRIVATE_KEY_PATH = "private_key.pem"  # Your PEM private key path
CLIENT_ID = "p6EuLQb6gFo8EoRySKJWxo4UK26pa6OpQsdtGU1RrYs"
TOKEN_ENDPOINT = "http://neutrino.neutrino-ai.com/oauth2/default/token"
FHIR_BASE_URL = "http://neutrino.neutrino-ai.com/apis/default/fhir"
OUTPUT_FILE = "patient_insurance_data.csv"

# --- Argument parsing ---

def parse_arguments():
    parser = argparse.ArgumentParser(description='Fetch FHIR data and export to CSV')
    parser.add_argument('--output-file', default=OUTPUT_FILE,
                        help=f'Path to output CSV file (default: {OUTPUT_FILE})')
    parser.add_argument('--verbose', '-v', action='store_true',
                        help='Enable verbose output')
    return parser.parse_args()

# --- JWT token generation ---

def generate_jwt_token():
    print("Generating JWT token...")
    try:
        with open(PRIVATE_KEY_PATH, "r") as f:
            private_key_pem = f.read()

        private_key = load_pem_private_key(private_key_pem.encode('utf-8'), password=None)

        header = {"alg": "RS384", "kid": "openemr-key-01", "typ": "JWT"}
        payload = {
            "iss": CLIENT_ID,
            "sub": CLIENT_ID,
            "aud": TOKEN_ENDPOINT,
            "jti": str(uuid4()),
            "exp": int(time.time()) + 300  # 5 minutes expiry
        }

        header_json = json.dumps(header, separators=(',', ':')).encode('utf-8')
        payload_json = json.dumps(payload, separators=(',', ':')).encode('utf-8')

        header_b64 = base64.urlsafe_b64encode(header_json).rstrip(b'=').decode('utf-8')
        payload_b64 = base64.urlsafe_b64encode(payload_json).rstrip(b'=').decode('utf-8')

        message = f"{header_b64}.{payload_b64}".encode('utf-8')

        signature = private_key.sign(
            message,
            padding.PKCS1v15(),
            hashes.SHA384()
        )

        signature_b64 = base64.urlsafe_b64encode(signature).rstrip(b'=').decode('utf-8')

        jwt_token = f"{header_b64}.{payload_b64}.{signature_b64}"
        return jwt_token
    except Exception as e:
        print(f"Error generating JWT token: {e}")
        return None

# --- Get OAuth2 Access Token ---

def get_access_token(jwt_token):
    print("Getting access token...")
    try:
        data = {
            "grant_type": "client_credentials",
            "client_assertion_type": "urn:ietf:params:oauth:client-assertion-type:jwt-bearer",
            "client_assertion": jwt_token,
            "scope": (
                "openid offline_access api:oemr api:fhir api:port "
                "system/Patient.read system/Procedure.read system/Coverage.read system/Condition.read "
                "system/Practitioner.read system/Encounter.read system/Observation.read "
                "system/AllergyIntolerance.read system/MedicationRequest.read system/Organization.read"
            )
        }
        response = requests.post(TOKEN_ENDPOINT, data=data, headers={"Content-Type": "application/x-www-form-urlencoded"})
        token_data = response.json()
        access_token = token_data.get("access_token")
        if access_token:
            print("Successfully obtained access token")
            return access_token
        else:
            print(f"Failed to get access token: {token_data}")
            return None
    except Exception as e:
        print(f"Error getting access token: {e}")
        return None

# --- Helper to safely GET JSON ---

def safe_get_json(url, headers):
    try:
        response = requests.get(url, headers=headers)
        if response.status_code == 200:
            return response.json()
        else:
            print(f"Failed GET {url} → HTTP {response.status_code}")
            return None
    except Exception as e:
        print(f"Error fetching data from {url}: {e}")
        return None

# --- Get Organization name from reference ---

def get_insurance_payer_name(payer_reference, fhir_headers, verbose=False):
    """
    Given a payer reference string like 'Organization/{id}', fetch the Organization and return its name.
    Fallback: returns the last part of reference (the ID)
    """
    if not payer_reference:
        return "Unknown"
    parts = payer_reference.split('/')
    if len(parts) != 2 or parts[0] != "Organization":
        # Return as is if not an Organization reference
        return payer_reference
    org_id = parts[1]
    url = f"{FHIR_BASE_URL}/Organization/{org_id}"
    data = safe_get_json(url, fhir_headers)
    if data and "name" in data:
        if verbose:
            print(f"Resolved Organization {org_id} as name: {data['name']}")
        return data["name"]
    else:
        if verbose:
            print(f"Could not resolve Organization {org_id}, fallback to id")
        return org_id

# --- Fetch FHIR data including related resources ---

def fetch_fhir_data(access_token, verbose=False):
    print("Fetching FHIR data...")
    fhir_headers = {
        "Authorization": f"Bearer {access_token}",
        "Accept": "application/fhir+json"
    }

    output_data = {}

    # Fetch Patients
    print("Fetching patients...")
    patients = safe_get_json(f"{FHIR_BASE_URL}/Patient", fhir_headers)
    patient_entries = patients.get("entry", []) if patients else []

    output_data["patients"] = []

    for patient in patient_entries:
        patient_resource = patient.get("resource", {})
        patient_id = patient_resource.get("id")

        if verbose:
            patient_name = " ".join([
                " ".join(patient_resource.get("name", [{}])[0].get("given", [])),
                patient_resource.get("name", [{}])[0].get("family", "")
            ]).strip()
            print(f"Processing patient {patient_name} ({patient_id})...")

        patient_record = {
            "patient_resource": patient_resource,
            "coverage": None,
            "condition": None,
            "practitioner_roles": None,
            "encounters": None
        }

        # Fetch related Coverages
        # Fetch related Coverages
        patient_record["coverage"] = safe_get_json(f"{FHIR_BASE_URL}/Coverage?patient={patient_id}", fhir_headers)

        # Fetch Conditions
        # Fetch Conditions
        patient_record["condition"] = safe_get_json(f"{FHIR_BASE_URL}/Condition?patient={patient_id}", fhir_headers)

        # Fetch PractitionerRole (for linked practitioners)
        # Fetch PractitionerRole (for linked practitioners)
        patient_record["practitioner_roles"] = safe_get_json(f"{FHIR_BASE_URL}/PractitionerRole?patient={patient_id}", fhir_headers)

        # If no PractitionerRole linked, fallback to fetching Encounters & later extract practitioners from them
        if not patient_record["practitioner_roles"]:
            if verbose:
                print(f"No PractitionerRole found for patient {patient_id}. Trying Encounter query...")
            # Fetch Encounters
            encounters = safe_get_json(f"{FHIR_BASE_URL}/Encounter?patient={patient_id}", fhir_headers)
            patient_record["encounters"] = encounters

        output_data["patients"].append(patient_record)

        # Sleep to avoid rate limit
        time.sleep(0.5)

    print(f"Fetched data for {len(output_data['patients'])} patients.")
    return output_data

# --- Extract provider NPIs from PractitionerRole ---

def extract_provider_numbers(practitioner_roles_resource):
    if not practitioner_roles_resource or not practitioner_roles_resource.get("entry"):
        return []

    provider_numbers = []
    for entry in practitioner_roles_resource.get("entry", []):
        resource = entry.get("resource", {})
        if resource.get("identifier"):
            for identifier in resource["identifier"]:
                val = identifier.get("value")
                if val:
                    provider_numbers.append(val)
    return provider_numbers

# --- Extract telecom from Practitioners referenced in PractitionerRole ---

def fetch_practitioners_telecom(practitioner_roles_resource, fhir_headers):
    if not practitioner_roles_resource or not practitioner_roles_resource.get("entry"):
        return ""

    # Only collect work phone numbers
    work_phones = []

    for entry in practitioner_roles_resource.get("entry", []):
        pr_role = entry.get("resource", {})
        practitioner_ref_full = pr_role.get("practitioner", {}).get("reference")
        if practitioner_ref_full:
            practitioner_ref = practitioner_ref_full.split("/")[-1]
            practitioner_url = f"{FHIR_BASE_URL}/Practitioner/{practitioner_ref}"
            practitioner_data = safe_get_json(practitioner_url, fhir_headers)
            if practitioner_data:
                telecom_entries = practitioner_data.get("telecom", [])
                for telecom in telecom_entries:
                    system = telecom.get("system", "")
                    value = telecom.get("value", "")
                    use = telecom.get("use", "")
                    
                    # Only include work phone numbers - just the value
                    if system == "phone" and use == "work":
                        work_phones.append(value)

    # Remove duplicates
    work_phones = list(set(work_phones))
    
    # If no work phones found, try to fetch all practitioners and find matching ones by NPI
    if not work_phones:
        # Get the provider NPI from the PractitionerRole if available
        provider_npis = extract_provider_numbers(practitioner_roles_resource)
        if provider_npis:
            # Fetch all practitioners
            practitioners_url = f"{FHIR_BASE_URL}/Practitioner"
            all_practitioners = safe_get_json(practitioners_url, fhir_headers)
            if all_practitioners and all_practitioners.get("entry"):
                for entry in all_practitioners.get("entry", []):
                    practitioner = entry.get("resource", {})
                    identifiers = practitioner.get("identifier", [])
                    for identifier in identifiers:
                        if identifier.get("system", "").endswith("us-npi"):
                            npi = identifier.get("value", "")
                            if npi in provider_npis:
                                telecom_entries = practitioner.get("telecom", [])
                                for telecom in telecom_entries:
                                    system = telecom.get("system", "")
                                    value = telecom.get("value", "")
                                    use = telecom.get("use", "")
                                    
                                    # Only include work phone numbers - just the value
                                    if system == "phone" and use == "work":
                                        work_phones.append(value)
            
            # Remove duplicates
            work_phones = list(set(work_phones))
    
    return ", ".join(work_phones)

# --- Extract provider NPI fallback from Encounters ---

def extract_provider_no(encounter_data, fhir_headers):
    if not encounter_data or not encounter_data.get("entry"):
        return ""

    for entry in encounter_data["entry"]:
        resource = entry.get("resource", {})
        participants = resource.get("participant", [])
        for participant in participants:
            actor = participant.get("individual", {})
            if actor and "reference" in actor:
                practitioner_ref = actor["reference"].split("/")[-1]
                practitioner_url = f"{FHIR_BASE_URL}/Practitioner/{practitioner_ref}"
                practitioner_data = safe_get_json(practitioner_url, fhir_headers)
                if practitioner_data:
                    for identifier in practitioner_data.get("identifier", []):
                        if identifier.get("system", "").endswith("us-npi"):
                            return identifier.get("value", "")
    return ""

# --- Extract all required fields from patient record ---

def extract_patient_data(patient_record, fhir_headers, verbose=False):
    patient_resource = patient_record.get("patient_resource", {})

    # Basic patient name and dob
    patient_name = ""
    dob = patient_resource.get("birthDate", "")
    if patient_resource.get("name"):
        first_name_parts = patient_resource.get("name", [{}])[0].get("given", [])
        family_name = patient_resource.get("name", [{}])[0].get("family", "")
        patient_name = " ".join(first_name_parts + [family_name]).strip()

    # Initialize insurance data defaults
    insurance_data = {
        "payer_name": "Unknown",
        "insurance_type": "Unknown",
        "plan_name": "Unknown",
        "subscriber_id": "",
        "group_id": ""
    }

    # Extract insurance data and resolve payer name
    coverage = patient_record.get("coverage", {})
    if coverage and coverage.get("entry"):
        for entry in coverage.get("entry", []):
            resource = entry.get("resource", {})
            if not resource:
                continue
            payor_ref = None
            if resource.get('payor') and len(resource['payor']) > 0:
                payor_ref = resource['payor'][0].get('reference', '')
                insurance_data["payer_name"] = get_insurance_payer_name(payor_ref, fhir_headers, verbose=verbose)
            if resource.get('relationship') and resource['relationship'].get('coding'):
                relationship = resource['relationship']['coding'][0].get('code', '')
                insurance_data["insurance_type"] = "Primary" if relationship == "self" else "Secondary"
            if resource.get('identifier') and len(resource['identifier']) > 0:
                insurance_data["subscriber_id"] = resource['identifier'][0].get('value', '')
            if resource.get('extension'):
                for ext in resource['extension']:
                    if ext.get('url') == 'http://example.org/fhir/StructureDefinition/group-number':
                        insurance_data["group_id"] = ext.get('valueString', '')
                        break
            if resource.get('class') and len(resource['class']) > 0:
                insurance_data["plan_name"] = resource['class'][0].get('name', 'Unknown')

    # Extract diagnosis code (first found)
    diagnosis_code = ""
    condition = patient_record.get("condition", {})
    if condition and condition.get("entry"):
        for entry in condition.get("entry", []):
            resource = entry.get("resource", {})
            if resource and resource.get("code") and resource.get("code").get("coding"):
                diagnosis_code = resource.get("code").get("coding")[0].get("code", "")
                break

    # Provider numbers from PractitionerRole
    provider_numbers = extract_provider_numbers(patient_record.get("practitioner_roles"))
    provider_no_str = ", ".join(set(provider_numbers)) if provider_numbers else ""

    # Provider telecom strings fetched from linked Practitioners
    provider_telecom = fetch_practitioners_telecom(patient_record.get("practitioner_roles"), fhir_headers)

    # Fallback: if no provider NPI found, try extracting from Encounters
    if not provider_no_str:
        encounter_data = patient_record.get("encounters")
        provider_no_str = extract_provider_no(encounter_data, fhir_headers=fhir_headers) or "Unknown"
        
        # If no provider telecom found from PractitionerRole, try to get it from Encounters
        if not provider_telecom:
            for entry in encounter_data.get("entry", []) if encounter_data and encounter_data.get("entry") else []:
                resource = entry.get("resource", {})
                participants = resource.get("participant", [])
                for participant in participants:
                    actor = participant.get("individual", {})
                    if actor and "reference" in actor:
                        practitioner_ref = actor["reference"].split("/")[-1]
                        practitioner_url = f"{FHIR_BASE_URL}/Practitioner/{practitioner_ref}"
                        practitioner_data = safe_get_json(practitioner_url, fhir_headers)
                        if practitioner_data and practitioner_data.get("telecom"):
                            work_phones = []
                            
                            for telecom in practitioner_data.get("telecom", []):
                                system = telecom.get("system", "")
                                value = telecom.get("value", "")
                                use = telecom.get("use", "")
                                
                                # Only include work phone numbers - just the value
                                if system == "phone" and use == "work":
                                    work_phones.append(value)
                            
                            # Remove duplicates
                            work_phones = list(set(work_phones))
                            if work_phones:
                                provider_telecom = ", ".join(work_phones)
                                break
                if provider_telecom:
                    break
            
            # If still no telecom found, try direct lookup by NPI
            if not provider_telecom and provider_no_str and provider_no_str != "Unknown":
                # Fetch all practitioners
                practitioners_url = f"{FHIR_BASE_URL}/Practitioner"
                all_practitioners = safe_get_json(practitioners_url, fhir_headers)
                if all_practitioners and all_practitioners.get("entry"):
                    for entry in all_practitioners.get("entry", []):
                        practitioner = entry.get("resource", {})
                        identifiers = practitioner.get("identifier", [])
                        for identifier in identifiers:
                            if identifier.get("system", "").endswith("us-npi") and identifier.get("value") == provider_no_str:
                                telecom_entries = practitioner.get("telecom", [])
                                if telecom_entries:
                                    work_phones = []
                                    
                                    for telecom in telecom_entries:
                                        system = telecom.get("system", "")
                                        value = telecom.get("value", "")
                                        use = telecom.get("use", "")
                                        
                                        # Only include work phone numbers - just the value
                                        if system == "phone" and use == "work":
                                            work_phones.append(value)
                                    
                                    # Remove duplicates
                                    work_phones = list(set(work_phones))
                                    if work_phones:
                                        provider_telecom = ", ".join(work_phones)
                                        break
                        if provider_telecom:
                            break

    if verbose:
        print(f"Patient: {patient_name}, Provider No: {provider_no_str}, Telecom: {provider_telecom}")

    return {
        "patient__name": patient_name,
        "dob": dob,
        "insurance_payer_name": insurance_data["payer_name"],
        "insurance_type": insurance_data["insurance_type"],
        "plan_name": insurance_data["plan_name"],
        "subscriber_id": insurance_data["subscriber_id"],
        "group_id": insurance_data["group_id"],
        "diagnosis_code": diagnosis_code,
        "provider_no": provider_no_str,
        "provider_telecom": provider_telecom
    }

# --- Save data to CSV ---

def save_to_csv(data, filename, fieldnames):
    try:
        with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(data)
        print(f"Saved {len(data)} records to {filename}")
    except Exception as e:
        print(f"Error writing CSV file: {e}")

# --- Main function ---

def main():
    args = parse_arguments()

    jwt_token = generate_jwt_token()
    if not jwt_token:
        print("Failed to generate JWT token. Exiting.")
        sys.exit(1)

    access_token = get_access_token(jwt_token)
    if not access_token:
        print("Failed to get access token. Exiting.")
        sys.exit(1)

    fhir_headers = {
        "Authorization": f"Bearer {access_token}",
        "Accept": "application/fhir+json"
    }

    fhir_data = fetch_fhir_data(access_token, verbose=args.verbose)
    
    if not fhir_data:
        print("Failed to fetch FHIR data. Exiting.")
        sys.exit(1)

    try:
        patients = fhir_data.get("patients", [])
        output_data = []

        for patient_record in patients:
            patient_data = extract_patient_data(patient_record, fhir_headers, verbose=args.verbose)
            output_data.append(patient_data)

        fieldnames = [
            "patient__name",
            "dob",
            "insurance_payer_name",
            "insurance_type",
            "plan_name",
            "subscriber_id",
            "group_id",
            "diagnosis_code",
            "provider_no",
            "provider_telecom"
        ]

        save_to_csv(output_data, args.output_file, fieldnames)

        print("Patient insurance data export completed successfully!")

    except Exception as e:
        print(f"Error during export: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
