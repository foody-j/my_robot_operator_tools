import time
import tkinter as tk
from tkinter import messagebox, ttk

import rclpy
from std_msgs.msg import String


COMMAND_TOPIC = "/extruder/command"
STATUS_TOPIC = "/extruder/status"
MOTORS = ("A", "B", "C")
DEFAULT_INTERVALS_US = {"A": 50, "B": 3000, "C": 50}


class ExtruderGui:
    def __init__(self, root, node):
        self.root = root
        self.node = node
        self.command_pub = node.create_publisher(String, COMMAND_TOPIC, 10)
        self.status_sub = node.create_subscription(
            String, STATUS_TOPIC, self._status_callback, 10
        )

        self.root.title("Extruder Control")
        self.root.geometry("520x460")
        self.root.minsize(480, 420)

        self.status_var = tk.StringVar(value="Status: waiting")
        self.last_rx_var = tk.StringVar(value="Last RX: -")
        self.last_tx_var = tk.StringVar(value="Last TX: -")
        self.mode_var = tk.StringVar(value="ROS")
        self.interval_vars = {
            motor: tk.IntVar(value=DEFAULT_INTERVALS_US[motor])
            for motor in MOTORS
        }
        self.direction_vars = {
            motor: tk.IntVar(value=0)
            for motor in MOTORS
        }
        self.run_vars = {
            motor: tk.StringVar(value=f"{motor}: unknown")
            for motor in MOTORS
        }

        self._build_ui()
        self.root.after(300, self.request_status)
        self._spin_ros()

    def _build_ui(self):
        frame = ttk.Frame(self.root, padding=16)
        frame.pack(fill="both", expand=True)

        title_row = ttk.Frame(frame)
        title_row.pack(fill="x")
        ttk.Label(
            title_row, text="Extruder Control", font=("Sans", 15, "bold")
        ).pack(side="left")
        ttk.Button(
            title_row, text="STOP ALL", command=self.stop_all
        ).pack(side="right", ipadx=10, ipady=4)

        ttk.Label(
            frame,
            text="Robot Launch가 실행 중이면 extruder_serial_node가 /dev/ttyUSB0로 Arduino에 명령을 보냅니다.",
            foreground="#555555",
            wraplength=470,
        ).pack(anchor="w", pady=(8, 10))

        mode_box = ttk.LabelFrame(frame, text="Mode", padding=10)
        mode_box.pack(fill="x")
        ttk.Combobox(
            mode_box,
            textvariable=self.mode_var,
            values=("ROS", "MIXED", "MANUAL"),
            width=10,
            state="readonly",
        ).pack(side="left")
        ttk.Button(mode_box, text="Apply Mode", command=self.apply_mode).pack(
            side="left", padx=(8, 0)
        )
        ttk.Button(mode_box, text="STATUS", command=self.request_status).pack(
            side="left", padx=(8, 0)
        )

        motor_box = ttk.LabelFrame(frame, text="Motors", padding=10)
        motor_box.pack(fill="both", expand=True, pady=(12, 0))

        for motor in MOTORS:
            row = ttk.Frame(motor_box)
            row.pack(fill="x", pady=5)

            ttk.Label(row, text=motor, font=("Sans", 12, "bold"), width=3).pack(
                side="left"
            )
            ttk.Label(row, textvariable=self.run_vars[motor], width=12).pack(
                side="left", padx=(0, 8)
            )

            ttk.Label(row, text="Interval us").pack(side="left")
            ttk.Spinbox(
                row,
                from_=20,
                to=100000,
                increment=10,
                textvariable=self.interval_vars[motor],
                width=8,
            ).pack(side="left", padx=(4, 8))
            ttk.Button(
                row,
                text="Set",
                command=lambda motor=motor: self.set_interval(motor),
                width=5,
            ).pack(side="left")

            ttk.Checkbutton(
                row,
                text="Dir",
                variable=self.direction_vars[motor],
                command=lambda motor=motor: self.set_direction(motor),
            ).pack(side="left", padx=(8, 8))

            ttk.Button(
                row,
                text="START",
                command=lambda motor=motor: self.start_motor(motor),
                width=7,
            ).pack(side="left", padx=(0, 4))
            ttk.Button(
                row,
                text="STOP",
                command=lambda motor=motor: self.stop_motor(motor),
                width=7,
            ).pack(side="left")

        quick_box = ttk.LabelFrame(frame, text="Quick Setup", padding=10)
        quick_box.pack(fill="x", pady=(12, 0))
        ttk.Button(
            quick_box,
            text="ROS + Apply A/B/C Settings",
            command=self.apply_all_settings,
        ).pack(side="left")
        ttk.Label(
            quick_box,
            text="A가 압출 prime 대상. interval은 작을수록 빠릅니다.",
            foreground="#555555",
        ).pack(side="left", padx=(10, 0))

        log_box = ttk.LabelFrame(frame, text="Serial Status", padding=10)
        log_box.pack(fill="x", pady=(12, 0))
        ttk.Label(log_box, textvariable=self.status_var).pack(anchor="w")
        ttk.Label(log_box, textvariable=self.last_tx_var).pack(anchor="w", pady=(4, 0))
        ttk.Label(log_box, textvariable=self.last_rx_var).pack(anchor="w", pady=(4, 0))

    def _spin_ros(self):
        rclpy.spin_once(self.node, timeout_sec=0.0)
        self.root.after(50, self._spin_ros)

    def _publish(self, line):
        msg = String()
        msg.data = line
        self.command_pub.publish(msg)
        self.last_tx_var.set(f"Last TX: {line}")
        self.status_var.set("Command sent")

    def _status_callback(self, msg):
        line = msg.data.strip()
        self.last_rx_var.set(f"Last RX: {time.strftime('%H:%M:%S')}  {line}")
        self.status_var.set("Status: receiving")
        self._parse_status_line(line)

    def _parse_status_line(self, line):
        if line.startswith("MODE="):
            mode = line.split("=", 1)[1].strip()
            if mode in {"ROS", "MIXED", "MANUAL"}:
                self.mode_var.set(mode)
            return

        parts = line.split()
        if len(parts) < 4 or parts[0] not in MOTORS:
            return

        motor = parts[0]
        state = {}
        for part in parts[1:]:
            if "=" not in part:
                continue
            key, value = part.split("=", 1)
            state[key] = value

        if "RUN" in state:
            self.run_vars[motor].set(f"{motor}: {'RUN' if state['RUN'] == '1' else 'STOP'}")
        if "DIR" in state:
            self.direction_vars[motor].set(1 if state["DIR"] == "1" else 0)
        if "INTERVAL_US" in state:
            try:
                self.interval_vars[motor].set(int(state["INTERVAL_US"]))
            except ValueError:
                pass

    def apply_mode(self):
        self._publish(f"MODE {self.mode_var.get()}")

    def request_status(self):
        self._publish("STATUS")

    def set_interval(self, motor):
        interval = int(self.interval_vars[motor].get())
        if interval < 20:
            messagebox.showwarning("Interval", "interval_us must be at least 20.")
            return
        self._publish(f"INTERVAL_US {motor} {interval}")

    def set_direction(self, motor):
        self._publish(f"DIR {motor} {int(self.direction_vars[motor].get())}")

    def start_motor(self, motor):
        self._publish(f"START {motor}")
        self.run_vars[motor].set(f"{motor}: RUN")

    def stop_motor(self, motor):
        self._publish(f"STOP {motor}")
        self.run_vars[motor].set(f"{motor}: STOP")

    def stop_all(self):
        for motor in MOTORS:
            self._publish(f"STOP {motor}")
            self.run_vars[motor].set(f"{motor}: STOP")

    def apply_all_settings(self):
        self.mode_var.set("ROS")
        self._publish("MODE ROS")
        for motor in MOTORS:
            self.set_interval(motor)
            self.set_direction(motor)
        self.request_status()


def main():
    rclpy.init()
    node = rclpy.create_node("extruder_gui")
    root = tk.Tk()
    try:
        ExtruderGui(root, node)
        root.mainloop()
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
