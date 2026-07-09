import tkinter as tk
from tkinter import ttk

import rclpy
from std_srvs.srv import SetBool, Trigger


SET_SERVICE = "/can_logging/set_enabled"
STATUS_SERVICE = "/can_logging/status"


class LoggingGui:
    def __init__(self, root, node):
        self.root = root
        self.node = node
        self.set_client = node.create_client(SetBool, SET_SERVICE)
        self.status_client = node.create_client(Trigger, STATUS_SERVICE)

        self.root.title("Robot Logging")
        self.root.geometry("360x180")
        self.root.resizable(False, False)

        self.status_var = tk.StringVar(value="Logging: unknown")
        self.file_var = tk.StringVar(value="File: -")
        self.message_var = tk.StringVar(value="Waiting for services...")

        frame = ttk.Frame(root, padding=16)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, textvariable=self.status_var, font=("Sans", 14, "bold")).pack(anchor="w")
        ttk.Label(frame, textvariable=self.file_var).pack(anchor="w", pady=(6, 14))

        buttons = ttk.Frame(frame)
        buttons.pack(fill="x")
        ttk.Button(buttons, text="CAN Logging ON", command=lambda: self.set_logging(True)).pack(
            side="left", expand=True, fill="x", padx=(0, 6)
        )
        ttk.Button(buttons, text="CAN Logging OFF", command=lambda: self.set_logging(False)).pack(
            side="left", expand=True, fill="x", padx=(6, 0)
        )

        ttk.Button(frame, text="Refresh", command=self.refresh_status).pack(fill="x", pady=(12, 8))
        ttk.Label(frame, textvariable=self.message_var, foreground="#555555").pack(anchor="w")

        self.root.after(300, self.refresh_status)

    def _parse_status(self, message):
        enabled = "ON" in message
        file_text = "-"
        marker = "file="
        if marker in message:
            file_text = message.split(marker, 1)[1].strip()
        self.status_var.set(f"Logging: {'ON' if enabled else 'OFF'}")
        self.file_var.set(f"File: {file_text}")

    def _spin_until_done(self, future, timeout_ms=5000):
        waited = 0
        while not future.done() and waited < timeout_ms:
            rclpy.spin_once(self.node, timeout_sec=0.05)
            self.root.update_idletasks()
            waited += 50
        return future.done()

    def set_logging(self, enabled):
        if not self.set_client.wait_for_service(timeout_sec=0.2):
            self.message_var.set(f"Service unavailable: {SET_SERVICE}")
            return
        request = SetBool.Request()
        request.data = enabled
        future = self.set_client.call_async(request)
        if not self._spin_until_done(future):
            self.message_var.set("Set request timed out")
            return
        response = future.result()
        self.message_var.set(response.message)
        self._parse_status(response.message)

    def refresh_status(self):
        if not self.status_client.wait_for_service(timeout_sec=0.2):
            self.message_var.set(f"Service unavailable: {STATUS_SERVICE}")
            self.root.after(1000, self.refresh_status)
            return
        future = self.status_client.call_async(Trigger.Request())
        if self._spin_until_done(future, timeout_ms=1500):
            response = future.result()
            self.message_var.set(response.message)
            self._parse_status(response.message)
        self.root.after(1000, self.refresh_status)


def main():
    rclpy.init()
    node = rclpy.create_node("logging_gui")
    root = tk.Tk()
    LoggingGui(root, node)
    try:
        root.mainloop()
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
