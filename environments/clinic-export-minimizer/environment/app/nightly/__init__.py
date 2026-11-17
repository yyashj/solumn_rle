"""Nightly appointment exports for Sunrise Clinics.

    sources  -> read the EHR snapshot CSVs and join one record per appointment
    minimize -> keep only the fields a profile is allowed to see, pseudonymize the MRN
    cache    -> per-day staging cache of minimized rows (re-runs skip the EHR read)
    enrich   -> derived columns computed from minimized rows
    contract -> map rows to the vendor's column contract and validate
    sink     -> write CSV + manifest, drop to the vendor's SFTP inbox
"""

VERSION = "2.4.0"
