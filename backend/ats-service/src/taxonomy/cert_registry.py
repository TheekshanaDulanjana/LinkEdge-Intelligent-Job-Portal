"""
Issuer registry for CERTIFICATION_PATTERNS.

Every certification in the project is attributed to the organisation that issues it
(the authoritative source), with that issuer's official certification page.
This is an issuer-level reference: the page lists/defines the credential, but the URL
is not a per-certificate permalink. Notes flag credentials that need checking before use.

Source of the URLs: each issuer's own public certification site (listed below).
"""

ISSUERS: dict[str, dict] = {
    "AWS":        {"issuer": "Amazon Web Services", "url": "https://aws.amazon.com/certification/"},
    "Microsoft":  {"issuer": "Microsoft", "url": "https://learn.microsoft.com/en-us/credentials/browse/"},
    "CompTIA":    {"issuer": "CompTIA", "url": "https://www.comptia.org/certifications"},
    "Cisco":      {"issuer": "Cisco", "url": "https://www.cisco.com/site/us/en/learn/training-certifications/index.html"},
    "ISC2":       {"issuer": "ISC2", "url": "https://www.isc2.org/certifications"},
    "ISACA":      {"issuer": "ISACA", "url": "https://www.isaca.org/credentialing"},
    "EC-Council": {"issuer": "EC-Council", "url": "https://www.eccouncil.org/train-certify/"},
    "CNCF":       {"issuer": "CNCF / Linux Foundation", "url": "https://training.linuxfoundation.org/certification/"},
    "ScrumAlliance": {"issuer": "Scrum Alliance", "url": "https://www.scrumalliance.org/get-certified"},
    "PMI":        {"issuer": "Project Management Institute", "url": "https://www.pmi.org/certifications"},
    "PeopleCert": {"issuer": "PeopleCert (AXELOS)", "url": "https://www.peoplecert.org/"},
    "OffSec":     {"issuer": "OffSec", "url": "https://www.offsec.com/courses-and-certifications/"},
    "RedHat":     {"issuer": "Red Hat", "url": "https://www.redhat.com/en/services/certification"},
    "Google":     {"issuer": "Google", "url": "https://cloud.google.com/learn/certification"},
    "GoogleAnalytics": {"issuer": "Google", "url": "https://skillshop.withgoogle.com/"},
    "HashiCorp":  {"issuer": "HashiCorp", "url": "https://www.hashicorp.com/certification"},
    "LPI":        {"issuer": "Linux Professional Institute", "url": "https://www.lpi.org/our-certifications/"},
    "Oracle":     {"issuer": "Oracle", "url": "https://education.oracle.com/certification"},
    "Salesforce": {"issuer": "Salesforce", "url": "https://trailhead.salesforce.com/credentials"},
    "Databricks": {"issuer": "Databricks", "url": "https://www.databricks.com/learn/certification"},
    "ScaledAgile": {"issuer": "Scaled Agile, Inc.", "url": "https://scaledagile.com/get-safe-certified/"},
    "ASQ":        {"issuer": "ASQ (American Society for Quality)", "url": "https://asq.org/cert"},
    "TensorFlow": {"issuer": "Google / TensorFlow", "url": "https://www.tensorflow.org/certificate"},
}

# (prefix or exact canonical name, issuer key, optional note)
_RULES: list[tuple[str, str, str]] = [
    ("AWS ", "AWS", ""),
    ("Azure ", "Microsoft", ""),
    ("Microsoft Certified", "Microsoft", ""),
    ("MCSA", "Microsoft", "Retired by Microsoft (2021); keep for legacy CVs"),
    ("MCSE", "Microsoft", "Retired by Microsoft (2021); keep for legacy CVs"),
    ("CompTIA", "CompTIA", ""),
    ("Cisco", "Cisco", ""),
    ("CISSP", "ISC2", ""),
    ("CISM", "ISACA", ""),
    ("CEH", "EC-Council", ""),
    ("CKA", "CNCF", ""),
    ("CKS", "CNCF", ""),
    ("Certified Scrum", "ScrumAlliance", ""),
    ("PMP", "PMI", ""),
    ("PMI-ACP", "PMI", ""),
    ("PRINCE2", "PeopleCert", ""),
    ("ITIL", "PeopleCert", ""),
    ("OSCP", "OffSec", ""),
    ("RHCE", "RedHat", ""),
    ("RHCSA", "RedHat", ""),
    ("Google Analytics", "GoogleAnalytics", ""),
    ("Google ", "Google", ""),
    ("HashiCorp", "HashiCorp", ""),
    ("LPIC", "LPI", ""),
    ("Oracle", "Oracle", ""),
    ("Salesforce", "Salesforce", ""),
    ("Databricks", "Databricks", ""),
    ("SAFe", "ScaledAgile", ""),
    ("Lean Six Sigma", "ASQ", "Six Sigma bodies vary (ASQ, IASSC); generic reference"),
    ("Six Sigma", "ASQ", "Six Sigma bodies vary (ASQ, IASSC); generic reference"),
    ("TensorFlow", "TensorFlow", "Verify the programme is still offered before relying on it"),
]


def cert_reference(canonical: str) -> dict | None:
    """Issuer reference for a canonical certification name, or None."""
    for prefix, key, note in _RULES:
        if canonical.startswith(prefix):
            ref = dict(ISSUERS[key])
            if note:
                ref["note"] = note
            return ref
    return None
