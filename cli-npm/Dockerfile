FROM node:22-alpine
LABEL org.opencontainers.image.title="boxfor-mcp-server"
LABEL org.opencontainers.image.description="26-tool MCP server for isolated Ubuntu 24.04 Linux VMs & instant public HTTPS/WSS hosting"
LABEL org.opencontainers.image.source="https://github.com/boxforai/boxfor"
LABEL org.opencontainers.image.licenses="MIT"
RUN apk add --no-cache tar gzip ca-certificates
WORKDIR /app
COPY package.json glama.json server.json ./
COPY src ./src
COPY cli-npm ./cli-npm
USER node
ENTRYPOINT ["node", "/app/src/mcp-server.mjs"]
