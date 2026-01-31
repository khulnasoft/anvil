# Code Execution Sandboxing

Forge Evals provides secure, isolated code execution for evaluating LLM-generated code across multiple platforms.

## Overview

When evaluating code generation tasks, the framework executes LLM-generated code in a **hardened sandbox** to prevent malicious or buggy code from compromising the host system.

## Platform Support

### macOS - Seatbelt (sandbox-exec)

On macOS, Forge Evals uses the native **Seatbelt** sandboxing facility via `sandbox-exec`.

#### Security Features
- **Network Isolation**: Blocks all network access (TCP, UDP, DNS)
- **Filesystem Restrictions**: Read-only access to system libraries, write access limited to `/tmp`
- **Process Isolation**: Prevents spawning unauthorized child processes
- **No Privilege Escalation**: Cannot gain elevated permissions

#### Example Policy
```scheme
(version 1)
(deny default)
(allow process*)
(allow file-read*)
(allow file-write* (subpath "/tmp"))
(deny network*)
```

### Linux - Bubblewrap (bwrap)

On Linux, Forge Evals uses **Bubblewrap** for namespace-based isolation.

#### Security Features
- **Network Namespace Isolation**: `--unshare-net` creates isolated network stack
- **PID Namespace Isolation**: `--unshare-pid` prevents process visibility
- **Filesystem Virtualization**: Read-only bind mounts for system directories
- **Tmpfs for Writes**: Ephemeral `/tmp` that doesn't persist
- **Parent Death Signal**: Sandbox terminates if parent process dies

#### Installation
```bash
# Ubuntu/Debian
sudo apt-get install bubblewrap

# Fedora/RHEL
sudo dnf install bubblewrap

# Arch Linux
sudo pacman -S bubblewrap
```

#### Example Command
```bash
bwrap \
  --unshare-net \
  --unshare-pid \
  --die-with-parent \
  --ro-bind /usr /usr \
  --ro-bind /bin /bin \
  --ro-bind /lib /lib \
  --tmpfs /tmp \
  -- python3 -c "print('Hello')"
```

## Configuration

### Sandbox Settings

```yaml
# In your eval.yaml
config:
  sandbox:
    timeout_seconds: 30        # Maximum execution time
    max_memory_mb: 512         # Memory limit (advisory)
    allow_network: false       # Network access (default: false)
    working_dir: null          # Custom working directory
```

### Python API

```python
from forge_evals.sandbox import SandboxConfig, CodeExecutor

config = SandboxConfig(
    timeout_seconds=30,
    max_memory_mb=512,
    allow_network=False,
)

executor = CodeExecutor(config)
result = await executor.execute_python(code)

print(f"Exit Code: {result.exit_code}")
print(f"Output: {result.stdout}")
print(f"Execution Time: {result.execution_time_ms}ms")
```

## Supported Languages

### Python
- **Interpreter**: `python3`
- **Timeout**: Signal-based (SIGALRM)
- **Isolation**: Full sandbox on macOS/Linux

### JavaScript (Node.js)
- **Runtime**: `node`
- **Timeout**: setTimeout-based
- **Isolation**: Full sandbox on macOS/Linux

### Bash
- **Shell**: `bash`
- **Timeout**: Process timeout
- **Isolation**: Full sandbox on macOS/Linux

## Security Considerations

### What's Protected
✅ **Network Access**: Completely blocked  
✅ **File System**: Read-only except `/tmp`  
✅ **Process Spawning**: Limited to sandbox  
✅ **Resource Exhaustion**: Timeout enforced  

### What's NOT Protected
⚠️ **CPU Bombs**: Infinite loops will timeout but consume CPU  
⚠️ **Memory Bombs**: No hard memory limit (OS-dependent)  
⚠️ **Fork Bombs**: PID namespace helps but not foolproof  

### Best Practices

1. **Always Use Sandboxing**: Never disable for untrusted code
2. **Set Conservative Timeouts**: Default 30s is reasonable
3. **Monitor Resource Usage**: Track execution metrics
4. **Review Generated Code**: Inspect before execution when possible
5. **Use Dedicated Hardware**: Run evaluations on isolated machines

## Troubleshooting

### macOS: "sandbox-exec: command not found"
This should never happen on macOS as `sandbox-exec` is built-in. If you see this, your macOS installation may be corrupted.

### Linux: "bwrap: command not found"
Install bubblewrap:
```bash
sudo apt-get install bubblewrap  # Debian/Ubuntu
```

### Permission Denied Errors
Ensure the working directory and `/tmp` are accessible:
```bash
chmod 755 /tmp
```

### Timeout Issues
If legitimate code is timing out, increase the timeout:
```yaml
config:
  sandbox:
    timeout_seconds: 60  # Increase from default 30s
```

## Performance Impact

| Metric | Native | Sandboxed (macOS) | Sandboxed (Linux) |
|--------|--------|-------------------|-------------------|
| Startup Overhead | ~10ms | ~50ms | ~100ms |
| Runtime Overhead | 0% | <5% | <10% |
| Memory Overhead | 0MB | ~5MB | ~10MB |

The overhead is negligible for most evaluation workloads.

## Future Enhancements

- **Docker Integration**: Container-based isolation for maximum portability
- **Resource Limits**: Hard memory and CPU limits via cgroups
- **Windows Support**: Using Windows Sandbox or WSL2
- **Custom Policies**: User-defined sandbox profiles
