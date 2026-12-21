"""Runnable trusted native SDK example. Uses an isolated synthetic database."""

import json
import os
from dataclasses import asdict
from tempfile import TemporaryDirectory


def main():
    with TemporaryDirectory(prefix="balaji-native-example-") as directory:
        os.environ["BALAJI_HOME"] = directory
        os.environ["BALAJI_DB"] = os.path.join(directory, "example.sqlite3")
        from balaji import storage
        from balaji.mcp import dispatcher, state
        from balaji.mcp.sdk import register_native
        from balaji.mcp.types import Outcome

        storage.init_db()

        def add(args, cancel):
            cancel.check()
            value = args["a"] + args["b"]
            return Outcome("success", f"Sum is {value}.", {"sum": value})

        def verify(args, result, cancel):
            cancel.check()
            return result.data["sum"] - args["a"] == args["b"]

        tool = register_native(
            namespace="example",
            name="add",
            description="Add two integers",
            version="1.0.0",
            input_schema={
                "type": "object",
                "properties": {"a": {"type": "integer"}, "b": {"type": "integer"}},
                "required": ["a", "b"],
                "additionalProperties": False,
            },
            output_schema={"type": "object", "properties": {"sum": {"type": "integer"}}, "required": ["sum"]},
            permission="system.read",
            handler=add,
            verifier=verify,
            capabilities=("arithmetic",),
            timeout=2,
        )
        # Trusted user/application code grants only this exact registered tool.
        state.set_permission(tool, "once")
        result = dispatcher.invoke(tool.id, {"a": 7, "b": 12}, state.local_caller("example"))
        print(json.dumps(asdict(result), indent=2))
        assert result.ok and result.verification == "verified"


if __name__ == "__main__":
    main()
