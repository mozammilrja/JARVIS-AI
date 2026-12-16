# Local Python plugin SDK

**Version:** 1.0.0 | **Manifest schema:** 1.0 | **Requirement:** `PLUG-006`

The [example](../../packages/plugin-sdk/examples/count/server.py) counts words in supplied text. It needs no filesystem or network grants. The [Python runtime](../../packages/plugin-sdk/jarvis_sdk.py) handles the MCP stdio subset used by the [local client](../03-ai/MCP-ARCHITECTURE.md). The [builder](../../packages/plugin-sdk/build_plugin.py) packages that runtime with the authored code and signs a [manifest](../../packages/plugin-sdk/manifest.schema.json) using the same schema, canonicalization and verification functions as the host.

## Build the example

Run as your normal user from the repository root with the backend installed in the development virtual environment. Building requires Python 3.12+, cryptography, the editable backend package and an unlocked Secret Service collection. The sandbox uses the system Python interpreter and Bubblewrap.

```bash
.venv/bin/python -I packages/plugin-sdk/build_plugin.py keygen local-demo
.venv/bin/python -I packages/plugin-sdk/build_plugin.py build local-demo packages/plugin-sdk/examples/count count-plugin
```

Generate a publisher key once. The alias selects a dedicated OS keyring entry. The CLI prints the public fingerprint, never exports the signing key and refuses to overwrite a key or output directory. Sign only source you have reviewed. The build reads two regular files from the chosen source directory, packages the server without importing it and writes a new directory containing `server.pyz` and `jarvis-plugin.json`. Keep credentials out of both files.

## Install and test

1. Place the output directory under an approved folder. Open Settings → Plugins & MCP servers → Plugins. Inspect the absolute directory path.
2. Compare the displayed fingerprint with the publisher through an independent channel. For your own example, compare it to the keygen output. Trust the matching fingerprint and inspect again. An invalid signature, unknown publisher, incompatible host or unexpected file blocks installation.
3. Review the exact digest, tool tiers and requested permissions. Approve installation. Installed plugins start disabled. Revoke optional grants before enabling. Enable only after checking the launch confirmation.
4. In the workflow builder, select `plugin.example_count.count_words` with arguments `{"text":"two words"}`. Validate, save, enable and start the workflow. Its output should contain `2`. The host treats all results as untrusted.
5. Disable before changing grants or removing trust. To update, inspect and approve a new build with the same plugin key. Verify publisher continuity manually. Replacement resets grants to the requested list and leaves the plugin disabled. To revert, review and reinstall a previously retained signed build.

## Authoring contract

Copy the example directory. Set the stable, lowercase, namespaced plugin key and publisher in [plugin.json](../../packages/plugin-sdk/examples/count/plugin.json). Declare each tool with its risk tier. The host accepts medium and high. Choose high for actions needing user approval. The host ignores tools absent from the signed manifest. Avoid name collisions after punctuation becomes underscores and each identifier is truncated to 48 characters.

The server calls `Plugin.tool(name, description, fields)` as a decorator and finishes with `Plugin.serve()`. The fields map lists required argument names and scalar JSON types (`string`, `integer`, `number`, `boolean`). The SDK advertises an object JSON Schema, rejects missing, unknown and incorrectly typed arguments, and returns text. Enforce semantic bounds in your handler. Keep it under the host's 30 second timeout. Reserve stdout for JSON-RPC, avoid logging inputs and secrets, and return concise output. The SDK suppresses handler exception details and limits the size of protocol messages. The protocol uses one UTF-8 JSON message per line, MCP version `2025-06-18`, and supports initialization, ping, tool discovery and calls.

The isolated interpreter uses only the Python standard library and the bundled SDK. The plugin directory and system runtime are read-only. Temporary storage is private. A `network` grant permits host network access, including local services. An `fs.read` grant exposes all approved roots read-only. Prefer no grants. Plugins must respect [tool sandboxing](../09-security/TOOL-SANDBOXING.md) and cannot approve their own calls.

## Compatibility and reproducibility

- Manifest schema `1.0` is exact. Unknown fields or schema versions fail validation. A new schema requires a host update and a freshly signed build. JSON Schema covers structure. The host additionally checks path safety, size limits, compatibility, publisher trust, file hashes and signature.
- Set `min_jarvis_version` to the oldest host you test. The host compares the three numeric version components and ignores prerelease suffixes. Test every target OS and interpreter. A successful manifest check alone does not exercise tool registration.
- Use semantic plugin versions. Increment patch for compatible fixes, minor for additive functionality and major for incompatible behavior. Prefer new tool names for breaking parameter changes so saved workflows fail visibly. Revalidate affected workflows after every update. Key rotation requires separate verification and trust of the new signing fingerprint.
- Run the tests below with Bubblewrap available. They build with ephemeral in-memory keys, compare the generated schema, test tamper rejection and exercise the signed example through JARVIS's sandboxed MCP client. They make no changes to your live publisher list or keyring.

```bash
.venv/bin/python -m pytest packages/plugin-sdk/tests
.venv/bin/python -I packages/plugin-sdk/build_plugin.py schema
```

The schema command emits the current backend manifest schema to stdout. Update the checked-in JSON alongside any intentional contract change.
