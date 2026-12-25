FROM node:22-alpine
WORKDIR /app
COPY package.json ./
COPY cli-npm ./cli-npm
ENTRYPOINT ["node", "/app/cli-npm/bin/boxfor.mjs", "mcp"]
