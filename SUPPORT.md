# Support

## Getting Help

If you run into issues with uspto-cli, here are the best places to get help:

### Bugs

Found a bug? [Open an issue](https://github.com/brian/uspto-cli/issues/new?template=bug_report.yml) with:
- The command you ran and its output
- Any error messages (redacted API key)
- Your Python version (`python --version`)

### New Features

Have an idea for a new feature? [Open an issue](https://github.com/brian/uspto-cli/issues/new?template=feature_request.yml) describing what you'd like to see.

### General Questions

Post questions or share your use cases in the [Discussions tab](https://github.com/brian/uspto-cli/discussions) (when enabled).

## Commands

Run `uspto --help` for a full list of commands and options. Individual command help is available with `uspto <command> --help`.

## Common Issues

### "API key not found" error

Make sure your key exists in `~/.uspto_api_key` (single line, no extra whitespace):

```bash
cat ~/.uspto_api_key | xxd  # should show only the key bytes
```

### Connection timeouts

The USPTO API has rate limits. If you see connection errors, wait a few seconds and retry. The tool uses a 30-second request timeout by default.

### No abstract/fulltext returned

This usually means the application's specification document is not available as XML archive. Try with different application numbers or check if the patent has been granted (use `uspto app <number>` to check status first).
