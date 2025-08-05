import csv
import os
from elevenlabs import ElevenLabs
import time

# Step 2.1: Initialize ElevenLabs client
API_KEY = "sk_62dceba045862d670f4caa6f3ecc15c8c6e79068df203157"  # Replace with your real API key
AGENT_ID = "agent_0601k1b5zhm2ek7vyx5ep5bwpdpx"   # Found in the agent URL
PHONE_ID = "phnum_01jz369qpse0ntpdbjgwyn9yrc"   # Found in the phone number settings
client = ElevenLabs(api_key=API_KEY)

# Step 2.2: Read CSV and loop through patients
with open("patient_insurance_data.csv", newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)

    for row in reader:
        # Build dynamic variables dictionary from CSV
        dyn_vars = {
            "patient__name": row["patient__name"],
            "dob": row["dob"],
            "insurance_payer_name": row["insurance_payer_name"],
            "insurance_type": row["insurance_type"],
            "provider_no": row["provider_no"],
            "provider_telecom": row["provider_telecom"],
        }

        # Step 2.3: Trigger outbound call
        response = client.conversational_ai.twilio.outbound_call(
            agent_id=AGENT_ID,
            agent_phone_number_id=PHONE_ID,
            to_number=row["phone_number"],
            conversation_initiation_client_data={
                "type": "conversation_initiation_client_data",
                "dynamic_variables": dyn_vars
            }
        )
        print(f"Call initiated to {row['phone_number']} — Response: {response}")
        time.sleep(1)  # Wait to respect rate limits
