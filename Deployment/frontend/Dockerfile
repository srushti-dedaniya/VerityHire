# VerityHire Frontend - Multi-stage Production Build served by Nginx
FROM node:22-alpine AS builder

WORKDIR /build

COPY Frontend/package.json Frontend/package-lock.json ./
RUN npm ci

COPY Frontend/ .
RUN npm run build

FROM nginx:1.27-alpine AS runtime

COPY --from=builder /build/dist /usr/share/nginx/html
COPY Deployment/frontend/nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD wget -q -O /dev/null http://127.0.0.1/ || exit 1

CMD ["nginx", "-g", "daemon off;"]
