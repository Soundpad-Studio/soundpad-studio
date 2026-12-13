## Summary

Describe what this pull request changes and why.

## Related Issue

Closes #(issue number)

## Type of Change

- [ ] Bug fix (non-breaking change that fixes an issue)
- [ ] New feature (non-breaking change that adds functionality)
- [ ] Security hardening
- [ ] Documentation / translation update
- [ ] CI / build / packaging improvement

## Platform & Verification Checklist

Please mark only what you actually tested:

- [ ] `python3 -m unittest discover -s tests -v` passes locally
- [ ] `python3 -m py_compile engine_server.py launcher.py` passes
- [ ] macOS SwiftUI compilation (`swiftc -O -framework MediaPlayer SwiftApp/SoundpadStudio.swift`) passes (if Swift code was modified)
- [ ] Tested with real audio hardware (specify OS & virtual cable below)
- [ ] Updated documentation / `CHANGELOG.md` if user-facing behavior changed
- [ ] Confirmed no secrets (`config.json`, API tokens) or copyrighted media files are included

### Test Environment (if applicable)
- **OS:**
- **Virtual Audio Cable:**
- **Notes / Screenshots:**
