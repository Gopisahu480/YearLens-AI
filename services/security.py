"""Bounded inputs and conservative contact-detail redaction."""
import re
import json

MAX_FILES = 10
MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_RECORDS = 500
MAX_PAYLOAD_BYTES = 300_000
EMAIL = re.compile(r'\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b')
PHONE = re.compile(r'(?<!\w)(?:\+?\d[\s().-]*){10,15}(?!\w)')

def redact_contacts(value):
    if isinstance(value, str):
        return PHONE.sub('[redacted phone]', EMAIL.sub('[redacted email]', value))
    if isinstance(value, dict):
        return {k: redact_contacts(v) for k, v in value.items() if str(k).lower() not in {'email','phone','address','name','contact'}}
    if isinstance(value, list):
        return [redact_contacts(v) for v in value]
    return value

def contains_contacts(text):
    return bool(EMAIL.search(text) or PHONE.search(text))

def build_payload(prompt, records):
    payload = json.dumps({'task': prompt, 'source_records': records}, default=str, ensure_ascii=False)
    if len(payload.encode('utf-8')) > MAX_PAYLOAD_BYTES:
        raise ValueError('AI input exceeds the size limit. Reduce uploaded data or start a fresh session.')
    return payload

def allowed_file(name, size):
    return 0 < size <= MAX_FILE_BYTES and name.lower().endswith(('.csv','.txt','.ics'))
