# Frozen public candidate package schema — December 19, 2026

This plan covers source preparation only. It does not authorize generating a real candidate package, uploading source or private inputs, extracting anything remotely, or executing another resource trial. The builder never imports or executes exported source. Its two harness SHA256 pins remain all-zero placeholders until those exact harness files pass independent source review. There is no CLI or environment override.

The package contains exactly **146 public members**: the 143 runtime files observed by the reviewed `runtime_identity.source_identity` enumeration, and `code/adapter.py`, `code/trial_cooperative.py`, `code/runtime-manifest.json`. The candidate is fixed to 2,162,536 runtime bytes and source fingerprint `a40ff2fefc4e46ba775c675c891df341687ef17f9c26238de024ddfd1707807e`. The exact runtime paths are the old 142-file public manifest's paths plus `vonneumann/core/cooperative_work.py`; the old manifest is itself pinned to SHA256 `8156895121d63c140e457b6b2b640522ad29cd9959a097416d7030093c2efbb8`.

This is JSON, not a general archive. Canonical JSON means UTF-8 `json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)` with no trailing newline, duplicate keys or unknown fields.

```json
{
  "format": "dashboard-cooperative-public-package-v1",
  "manifest_sha256": "SHA256 of the exact canonical manifest bytes",
  "manifest": {
    "format": "dashboard-cooperative-public-package-manifest-v1",
    "records": [
      {"path": "code/adapter.py", "bytes": 123, "sha256": "64 lowercase hex characters"}
    ]
  },
  "contents_base64": ["one strict canonical ASCII base64 string per record, in the same order"]
}
```

The shortened example illustrates structure; a valid package requires all **146** records and contents. Records are in strictly increasing path order. Every record has exactly `path`, `bytes` and `sha256`; `bytes` is an integer, not a Boolean. Decoded bytes must match both size and SHA256. The path is a normalized relative POSIX path without `.`/`..`, absolute prefix, backslash, NUL or `.env` component. The extraction allowlist is the exact 146 paths, not a broad path-pattern permission. Runtime members are prefixed `runtime/`; the only other prefix is `code/` with the three exact files above. There are no links, permissions, ownership, device files or executable archive hooks to interpret.

Both builder and staging validator use these fixed upper bounds:

| Bound | Value |
| --- | ---: |
| Canonical outer package bytes | 25,165,824 (24 MiB) |
| Canonical manifest bytes | 65,536 (64 KiB) |
| Each decoded member | 2,097,152 (2 MiB) |
| Sum of all 146 decoded members | 16,777,216 (16 MiB) |
| Exact record count | 146 |

The builder captures runtime source under the actual Dashboard worker directory only. It copies the maintained enumeration: the six `REQUIRED` files plus all allowlisted `vonneumann/**/*.py`. The maintained public Python namespace `vonneumann/research/` is part of that exact runtime allowlist; repository-level research snapshots, tests and caches are not packaged. Traversal never enters `ssl`, `.env`, home, test or unrelated research trees. It skips named Python caches without opening them. An extra Python source or unexpected runtime subdirectory is refused rather than incorporated.

Each source is opened through directory descriptors with `O_NOFOLLOW`; the final source must be a regular single-link file. Size, inode, device, mode, link count, mtime and ctime must remain stable through its bounded read. Cumulative runtime bytes are bounded during collection. A second inventory and full per-file hash pass refuses persistent changes during assembly. The exact candidate file count, byte count and metadata-list fingerprint must match before packaging. These checks detect observed changes; they are a local source snapshot, not remote attestation or a security claim against a privileged concurrent filesystem attacker.

`code/runtime-manifest.json` retains the old manifest's exact five-field shape: `lock_sha256`, `python_executable_sha256`, `records`, `requirements`, `runtime_sha256`. It preserves the old locked requirements SHA256, Linux Python executable SHA256 and 51 dependency version strings. Only `records` and `runtime_sha256` change to this candidate's exact 143 records and fingerprint. Preserving dependency metadata is not evidence of a fresh installed environment check; the future child must independently verify the actual executable and distributions. The outer manifest pins all three code members, including this generated manifest's exact bytes. Runtime source fingerprint, generated runtime-manifest file hash, outer manifest hash and package hash are distinct; no field hashes itself, and no circular hash dependency exists.

The builder's eventual output is a new exclusive local directory directly below `/private/tmp`, named `dashboard-cooperative-public-package-20261219-...`, mode 0700. Its public `package.json`, `package-manifest.json`, `runtime-manifest.json` and `BUILD-RECEIPT.json` files are created exclusively with mode 0600. Existing output is neither resumed nor replaced. The receipt contains only file sizes/hashes and fixed source identity, never raw source or credentials. Builder failure prints no raw source or exception details.

The separate staging owner validates the entire bounded canonical envelope, exact allowlist, hashes and body lengths before creating or owning any candidate output. The fixed future destination is the separate `cooperative-a40ff2fefc4e-20261219` child of the existing approved staging directory. The unchanged private `OLD/input` directory is outside the package. The future child must import only the extracted candidate runtime and its three code files, verify import origins and deny `/app` module mixing. A package hash placeholder prevents remote staging until reviewed actual generation and a separate literal repin. None of these plans authorize remote actions or a new one-shot trial.
