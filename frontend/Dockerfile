FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
# Rewrites are resolved at build time: point /api/* at the backend service.
ARG FORGE_API_URL=http://backend:8000
ENV FORGE_API_URL=$FORGE_API_URL NEXT_TELEMETRY_DISABLED=1
RUN npm run build

FROM node:22-alpine
WORKDIR /app
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1
COPY --from=build /app ./
# Run as the image's unprivileged `node` user; the app's files stay root-owned (read-only to it),
# only Next.js's own cache directory is writable.
RUN mkdir -p .next/cache && chown -R node:node .next/cache
USER node
EXPOSE 3000
CMD ["npm", "start"]
