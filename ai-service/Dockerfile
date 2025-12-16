FROM node:22-alpine

WORKDIR /app

ENV NODE_ENV=production

# Configure npm for better network reliability and clear cache
RUN npm config set fetch-retries 10 && \
    npm config set fetch-retry-mintimeout 20000 && \
    npm config set fetch-retry-maxtimeout 120000 && \
    npm cache clean --force

COPY package.json ./
# Install with retry logic and legacy peer deps fallback
RUN npm install --omit=dev --legacy-peer-deps || \
    (echo "Retry 1..." && sleep 10 && npm install --omit=dev --legacy-peer-deps) || \
    (echo "Retry 2..." && sleep 15 && npm install --omit=dev --legacy-peer-deps)

COPY server.mjs ./server.mjs

EXPOSE 8787

CMD ["node", "server.mjs"]


