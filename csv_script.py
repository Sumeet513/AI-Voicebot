import time
import json
import requests
import base64
import re
from uuid import uuid4
from datetime import datetime
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.serialization import load_pem_private_key
import argparse
import sys
import csv
import os

# Configuration
PRIVATE_KEY_PATH = "private_key.pem"
CLIENT_ID = "p6EuLQb6gFo8EoRySKJWxo4UK26pa6OpQsdtGU1RrYs"
TOKEN_ENDPOINT = "http://neutrino.neutrino-ai.com/oauth2/default/token"
FHIR_BASE_URL = "http://neutrino.neutrino-ai.com/apis/default/fhir"
OUTPUT_FILE = "patient_insurance_data.csv"

def parse_arguments():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(description='Fetch FHIR data and store in CSV file')
    parser.add_argument('--output-file', default=OUTPUT_FILE,
                       help=f'Path to output CSV file (default: {OUTPUT_FILE})')
    parser.add_argument('--verbose', '-v', action='store_true',
                       help='Enable verbose output')
    return parser.parse_args()

def generate_jwt_token():
    """Generate a JWT token for authentication"""
    print("Generating JWT token...")
    try:
        with open(PRIVATE_KEY_PATH, "r") as f:
            private_key_pem = f.read()
       
        # Load the private key
        private_key = load_pem_private_key(private_key_pem.encode('utf-8'), password=None)
       
        # Create the JWT header
        header = {"alg": "RS384", "kid": "openemr-key-01", "typ": "JWT"}
       
        # Create the JWT payload
        payload = {
            "iss": CLIENT_ID,
            "sub": CLIENT_ID,
            "aud": TOKEN_ENDPOINT,
            "jti": str(uuid4()),
            "exp": int(time.time()) + 300
        }
       
        # Encode the header and payload
        header_json = json.dumps(header, separators=(',', ':')).encode('utf-8')
        payload_json = json.dumps(payload, separators=(',', ':')).encode('utf-8')
       
        header_b64 = base64.urlsafe_b64encode(header_json).rstrip(b'=').decode('utf-8')
        payload_b64 = base64.urlsafe_b64encode(payload_json).rstrip(b'=').decode('utf-8')
       
        # Create the message to sign
        message = f"{header_b64}.{payload_b64}".encode('utf-8')
       
        # Sign the message
        signature = private_key.sign(
            message,
            padding.PKCS1v15(),
            hashes.SHA384()
        )
       
        # Encode the signature
        signature_b64 = base64.urlsafe_b64encode(signature).rstrip(b'=').decode('utf-8')
       
        # Create the JWT token
        jwt_token = f"{header_b64}.{payload_b64}.{signature_b64}"
        return jwt_token
    except Exception as e:
        print(f"Error generating JWT token: {e}")
        return None

def get_access_token(jwt_token):
    """Get an access token using the JWT token"""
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

def safe_get_json(url, headers):
    """Safely get JSON data from a URL"""
    try:
        response = requests.get(url, headers=headers)
        if response.status_code == 200:
            return response.json()
        else:
            print(f"Failed: {url} → {response.status_code}")
            return None
    except Exception as e:
        print(f"Error fetching data from {url}: {e}")
        return None

def fetch_fhir_data(access_token):
    """Fetch data from FHIR endpoints"""
    print("Fetching FHIR data...")
    fhir_headers = {
        "Authorization": f"Bearer {access_token}",
        "Accept": "application/fhir+json"
    }
   
    output_data = {}
   
    # Get Patients
    print("Fetching patients...")
    patients = safe_get_json(f"{FHIR_BASE_URL}/Patient", fhir_headers)
    patient_entries = patients.get("entry", []) if patients else []
   
    output_data["patients"] = []
   
    # Loop over each patient
    for patient in patient_entries:
        patient_resource = patient.get("resource", {})
        patient_id = patient_resource.get("id")
        patient_name = " ".join([
            " ".join(patient_resource.get("name", [{}])[0].get("given", [])),
            patient_resource.get("name", [{}])[0].get("family", "")
        ]).strip()
       
        print(f"Fetching data for patient {patient_name} ({patient_id})...")
       
        patient_record = {
            "patient_resource": patient_resource,
            "coverage": None,
            "condition": None
        }
       
        # Fetch associated resources
        patient_record["coverage"] = safe_get_json(f"{FHIR_BASE_URL}/Coverage?patient={patient_id}", fhir_headers)
        patient_record["condition"] = safe_get_json(f"{FHIR_BASE_URL}/Condition?patient={patient_id}", fhir_headers)
       
        output_data["patients"].append(patient_record)
       
        time.sleep(0.5)  # avoid hitting the server too quickly
   
    print(f"Fetched data for {len(output_data['patients'])} patients")
    return output_data

def extract_patient_data(patient_record):
    """Extract the required fields from patient record"""
    patient_resource = patient_record.get("patient_resource", {})
    
    # Patient basic info
    patient_id = patient_resource.get("id")
    name = patient_resource.get("name", [{}])[0] if patient_resource.get("name") else {}
    patient_name = " ".join([
        " ".join(name.get("given", [])),
        name.get("family", "")
    ]).strip()
    dob = patient_resource.get("birthDate", "")
    
    # Initialize insurance data with defaults
    insurance_data = {
        "payer_name": "Unknown",
        "insurance_type": "Unknown",
        "plan_name": "Unknown",
        "subscriber_id": "",
        "group_id": ""
    }
    
    # Extract insurance data from coverage
    coverage = patient_record.get("coverage", {})
    if coverage and coverage.get("entry"):
        for entry in coverage.get("entry", []):
            resource = entry.get("resource", {})
            if not resource:
                continue
                
            # Get payer name from payor reference
            if resource.get('payor') and len(resource['payor']) > 0:
                payer_ref = resource['payor'][0].get('reference', '').split('/')[-1]
                insurance_data["payer_name"] = payer_ref  # In a real system, you'd look up the organization name
                
            # Get insurance type from relationship
            if resource.get('relationship') and resource['relationship'].get('coding'):
                relationship = resource['relationship']['coding'][0].get('code', '')
                insurance_data["insurance_type"] = "Primary" if relationship == "self" else "Secondary"
            
            # Get subscriber ID
            if resource.get('identifier') and len(resource['identifier']) > 0:
                insurance_data["subscriber_id"] = resource['identifier'][0].get('value', '')
            
            # Get group ID (assuming it's in an extension)
            if resource.get('extension'):
                for ext in resource['extension']:
                    if ext.get('url') == 'http://example.org/fhir/StructureDefinition/group-number':
                        insurance_data["group_id"] = ext.get('valueString', '')
                        break
            
            # Get plan name (assuming it's in a class)
            if resource.get('class') and len(resource['class']) > 0:
                insurance_data["plan_name"] = resource['class'][0].get('name', 'Unknown')
    
    # Extract diagnosis code from conditions
    diagnosis_code = ""
    condition = patient_record.get("condition", {})
    if condition and condition.get("entry"):
        for entry in condition.get("entry", []):
            resource = entry.get("resource", {})
            if resource and resource.get("code") and resource.get("code").get("coding"):
                diagnosis_code = resource.get("code").get("coding")[0].get("code", "")
                break
    
    return {
        "patient__name": patient_name,
        "dob": dob,
        "insurance_payer_name": insurance_data["payer_name"],
        "insurance_type": insurance_data["insurance_type"],
        "plan_name": insurance_data["plan_name"],
        "subscriber_id": insurance_data["subscriber_id"],
        "group_id": insurance_data["group_id"],
        "diagnosis_code": diagnosis_code
    }

def save_to_csv(data, filename, fieldnames):
    """Save data to a CSV file"""
    with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(data)
    print(f"Saved {len(data)} records to {filename}")

def main():
    """Main function to run the script"""
    # Parse command line arguments
    args = parse_arguments()
   
    # Generate JWT token
    jwt_token = generate_jwt_token()
    if not jwt_token:
        print("Failed to generate JWT token. Exiting.")
        sys.exit(1)
   
    # Get access token
    access_token = get_access_token(jwt_token)
    if not access_token:
        print("Failed to get access token. Exiting.")
        sys.exit(1)
   
    # Fetch FHIR data
    fhir_data = fetch_fhir_data(access_token)
    if not fhir_data:
        print("Failed to fetch FHIR data. Exiting.")
        sys.exit(1)
   
    try:
        # Process all patients
        patients = fhir_data.get("patients", [])
        output_data = []
        
        for patient in patients:
            patient_data = extract_patient_data(patient)
            output_data.append(patient_data)
            
            if args.verbose:
                print(f"Processed patient: {patient_data['patient__name']}")
        
        # Define the field names in the order requested
        fieldnames = [
            "patient__name",
            "dob",
            "insurance_payer_name",
            "insurance_type",
            "plan_name",
            "subscriber_id",
            "group_id",
            "diagnosis_code"
        ]
        
        # Save to CSV
        save_to_csv(output_data, args.output_file, fieldnames)
       
        print("Patient insurance data export to CSV completed successfully!")
       
    except Exception as e:
        print(f"Error during export process: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()