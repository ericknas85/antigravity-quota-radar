FROM python:3.12-slim

WORKDIR /app

# Copy only the zero-dependency MCP server, plugin UI, and core scripts
COPY plugin/ ./plugin/
COPY skills/ ./skills/

ENV PYTHONUNBUFFERED=1

# Run the zero-dependency JSON-RPC 2.0 MCP server over stdio
ENTRYPOINT ["python", "plugin/bin/mcp_server.py"]
