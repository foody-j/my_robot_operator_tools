import argparse

import rclpy
from std_srvs.srv import SetBool, Trigger


SET_SERVICE = "/can_logging/set_enabled"
STATUS_SERVICE = "/can_logging/status"


def call_set(node, enabled):
    client = node.create_client(SetBool, SET_SERVICE)
    if not client.wait_for_service(timeout_sec=3.0):
        raise RuntimeError(f"service not available: {SET_SERVICE}")
    request = SetBool.Request()
    request.data = enabled
    future = client.call_async(request)
    rclpy.spin_until_future_complete(node, future, timeout_sec=5.0)
    if future.result() is None:
        raise RuntimeError("set request timed out")
    return future.result()


def call_status(node):
    client = node.create_client(Trigger, STATUS_SERVICE)
    if not client.wait_for_service(timeout_sec=3.0):
        raise RuntimeError(f"service not available: {STATUS_SERVICE}")
    future = client.call_async(Trigger.Request())
    rclpy.spin_until_future_complete(node, future, timeout_sec=5.0)
    if future.result() is None:
        raise RuntimeError("status request timed out")
    return future.result()


def main():
    parser = argparse.ArgumentParser(description="Control robot CAN CSV logging.")
    parser.add_argument("command", choices=["on", "off", "status"])
    args = parser.parse_args()

    rclpy.init()
    node = rclpy.create_node("logging_cli")
    try:
        if args.command == "status":
            response = call_status(node)
        else:
            response = call_set(node, args.command == "on")
        print(response.message)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
