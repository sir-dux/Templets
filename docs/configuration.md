# Configuration

## Configuration overview

This section describes configuration settings for the templets project.

### Configuration status

Configuration settings are pending administrator supply. No configuration settings have been defined for this project.

### Configuration areas

The following configuration areas are listed as placeholders. Specific settings are not supplied and are marked pending.

| Configuration area | Status | Notes |
| --- | --- | --- |
| Runtime mode | Pending | Not supplied; default bind address and public mode are not defined. |
| Trusted proxy boundary | Pending | Not supplied; trusted-proxy configuration is not defined. |
| Database path and permissions | Pending | Not supplied; database file location and restricted permissions are not defined. |
| Login throttling | Pending | Not supplied; failed-login limits and time windows are not defined. |
| Password hashing | Pending | Not supplied; algorithm, salt, and iteration count are not defined. |
| CSRF protection | Pending | Not supplied; CSRF token handling for state-changing requests is not defined. |
| Container settings | Pending | Not supplied; read-only root filesystem, dropped capabilities, and data volume are not defined. |
| Audit chain | Pending | Not supplied; audit-verification command and hash-chain storage are not defined. |

### Sample configuration file

A sample configuration file is pending. The following is a placeholder structure with all values marked pending/not supplied. Do not treat these values as defaults.

```text
# templets sample configuration (PLACEHOLDER - all values pending)
# Do not use these values in production; they are not supplied or approved.

[runtime]
mode = pending/not supplied
bind_address = pending/not supplied
trusted_proxy = pending/not supplied

[data]
database_path = pending/not supplied
restricted_permissions = pending/not supplied

[security]
login_throttle_limit = pending/not supplied
login_throttle_window_minutes = pending/not supplied
password_hash_algorithm = pending/not supplied
password_hash_iterations = pending/not supplied
csrf_protection_enabled = pending/not supplied

[audit]
hash_chain_enabled = pending/not supplied
audit_verification_command = pending/not supplied

[container]
non_root = pending/not supplied
read_only_root_filesystem = pending/not supplied
dropped_capabilities = pending/not supplied
persistent_data_volume = pending/not supplied
```

### Constraints

- Do not supply configuration values without administrator input.
- Mark all unsupplied configuration as pending, unresolved, or not supplied.

## Related documentation

- Architecture: `docs/architecture.md`
- Technical specifications: `docs/specification.md`
- Requirements: `docs/requirements.md`
