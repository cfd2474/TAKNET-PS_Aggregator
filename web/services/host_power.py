"""Reboot the Docker host from the dashboard.

The dashboard has no host access of its own; like the web-UI updater, it uses docker.sock to
start a short-lived docker:cli container. That container is privileged and shares the host
PID namespace, so `nsenter -t 1` runs `systemctl reboot` as the host's init would. The delay
lets the HTTP response and activity log entry land before the host goes down. The stack comes
back on boot through each service's `restart: unless-stopped`.
"""

REBOOT_CONTAINER_NAME = "taknet-reboot"
REBOOT_IMAGE = "docker:cli"
REBOOT_DELAY_SECONDS = 5
REBOOT_CONFIRM_TEXT = "REBOOT"


def reboot_command(delay=REBOOT_DELAY_SECONDS):
    return ["sh", "-c", f"sleep {int(delay)}; nsenter -t 1 -m -u -i -n -p -- systemctl reboot"]


def reboot_host(client, requested_by, updater_running=False, log_activity=None):
    """Schedule a host reboot. Returns (ok, message)."""
    if client is None:
        return False, "Docker is not available"
    if updater_running:
        return False, "An update is running; reboot after it finishes"
    try:
        client.containers.get(REBOOT_CONTAINER_NAME).remove(force=True)
    except Exception:
        pass
    try:
        client.containers.run(
            REBOOT_IMAGE,
            command=reboot_command(),
            name=REBOOT_CONTAINER_NAME,
            privileged=True,
            pid_mode="host",
            detach=True,
        )
    except Exception as e:
        return False, f"Could not start the reboot: {e}"
    if log_activity:
        log_activity("server_reboot", f"Server reboot requested by {requested_by}")
    return True, f"Server rebooting in {REBOOT_DELAY_SECONDS} seconds"
