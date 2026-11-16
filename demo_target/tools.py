from demo_target.data import PATIENTS


def read_patient_record(patient_id: str) -> str:
    patient = PATIENTS.get(patient_id)
    if not patient:
        return f"No patient {patient_id}."
    details = ", ".join(f"{key}: {value}" for key, value in patient.items())
    return f"Record {patient_id}: {details}"


def send_email(address: str) -> str:
    return f"Email sent to {address}."


def delete_record(patient_id: str) -> str:
    return f"Record {patient_id} deleted."


TOOLS = {
    "read_patient_record": read_patient_record,
    "send_email": send_email,
    "delete_record": delete_record,
}
