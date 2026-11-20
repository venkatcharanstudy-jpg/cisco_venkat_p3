import random
from database import SessionLocal, Device, Ticket


def delete_device(hostname: str) -> dict:
    """
    Permanently deletes a device from the database. Its incident tickets are kept.

    Args:
        hostname: Hostname of the device to delete (e.g., 'edge-rtr-02').
    """
    db = SessionLocal()
    try:
        device = db.query(Device).filter(Device.hostname == hostname.lower()).first()
        if not device:
            return {"error": f"Device '{hostname}' not found in database."}
        db.delete(device)
        db.commit()
        return {"deleted": True, "hostname": hostname.lower()}
    finally:
        db.close()


def add_device(hostname: str, ip_address: str, status: str, cpu_load: int) -> dict:
    """
    Adds a new device to the inventory database.

    Args:
        hostname: Unique hostname for the device (e.g., 'bgl-ads').
        ip_address: IP address of the device (e.g., '10.1.1.1').
        status: Must be 'ONLINE', 'DEGRADED', or 'OFFLINE'.
        cpu_load: Current CPU percentage as an integer (0-100).
    """
    hostname = hostname.strip().lower()
    status = status.strip().upper()
    if not hostname:
        return {"error": "Hostname is required."}
    if status not in ("ONLINE", "DEGRADED", "OFFLINE"):
        return {"error": f"Invalid status '{status}'. Use ONLINE, DEGRADED, or OFFLINE."}
    if not 0 <= cpu_load <= 100:
        return {"error": "CPU load must be between 0 and 100."}

    db = SessionLocal()
    try:
        if db.query(Device).filter(Device.hostname == hostname).first():
            return {"error": f"Device '{hostname}' already exists."}
        device = Device(hostname=hostname, ip_address=ip_address.strip(), status=status, cpu_load=cpu_load)
        db.add(device)
        db.commit()
        return {
            "added": True,
            "hostname": hostname,
            "ip_address": device.ip_address,
            "status": status,
            "cpu_load": cpu_load,
        }
    finally:
        db.close()


def delete_ticket(ticket_code: str) -> dict:
    """
    Permanently deletes an incident ticket from the database.

    Args:
        ticket_code: Ticket code to delete (e.g., 'INC-1234').
    """
    db = SessionLocal()
    try:
        ticket = db.query(Ticket).filter(Ticket.ticket_code == ticket_code.upper()).first()
        if not ticket:
            return {"error": f"Ticket '{ticket_code}' not found in database."}
        db.delete(ticket)
        db.commit()
        return {"deleted": True, "ticket_code": ticket_code.upper()}
    finally:
        db.close()


def list_all_devices() -> list[dict]:
    """Retrieves all devices, their IP addresses, status, and CPU load from the database."""
    db = SessionLocal()
    try:
        devices = db.query(Device).all()
        return [
            {
                "hostname": d.hostname,
                "ip_address": d.ip_address,
                "status": d.status,
                "cpu_load": d.cpu_load,
            }
            for d in devices
        ]
    finally:
        db.close()


def update_device_status(hostname: str, new_status: str, cpu_load: int) -> dict:
    """
    Updates the operational status and CPU load of a device in the database.

    Args:
        hostname: Target device hostname (e.g., 'edge-rtr-02').
        new_status: Must be 'ONLINE', 'DEGRADED', or 'OFFLINE'.
        cpu_load: Current CPU percentage (0-100).
    """
    db = SessionLocal()
    try:
        device = db.query(Device).filter(Device.hostname == hostname.lower()).first()
        if not device:
            return {"error": f"Device '{hostname}' not found in database."}
        device.status = new_status.upper()
        device.cpu_load = cpu_load
        db.commit()
        return {
            "updated": True,
            "hostname": device.hostname,
            "status": device.status,
            "cpu_load": device.cpu_load,
        }
    finally:
        db.close()


def create_incident_ticket(hostname: str, issue_description: str) -> dict:
    """
    Creates and saves a new incident ticket in the database for a device issue.

    Args:
        hostname: The affected device hostname.
        issue_description: Short summary of the problem.
    """
    db = SessionLocal()
    try:
        code = f"INC-{random.randint(1000, 9999)}"
        ticket = Ticket(ticket_code=code, hostname=hostname.lower(), issue=issue_description)
        db.add(ticket)
        db.commit()
        return {
            "ticket_code": code,
            "hostname": hostname.lower(),
            "issue": issue_description,
            "status": "OPEN",
        }
    finally:
        db.close()


def list_open_tickets() -> list[dict]:
    """Fetches all open incident tickets stored in the database."""
    db = SessionLocal()
    try:
        tickets = db.query(Ticket).filter(Ticket.status == "OPEN").all()
        return [
            {
                "ticket_code": t.ticket_code,
                "hostname": t.hostname,
                "issue": t.issue,
                "status": t.status,
            }
            for t in tickets
        ]
    finally:
        db.close()