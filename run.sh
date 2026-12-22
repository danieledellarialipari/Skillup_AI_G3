
#!/bin/bash
set -e

fastmcp run server.py \
  --transport streamable-http \
  --host 127.0.0.1 \
  --port 8765
