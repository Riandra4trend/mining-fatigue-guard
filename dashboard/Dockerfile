# The control-room dashboard: built with Node, served by nginx, which also proxies the API and the WebSocket.
FROM node:24-alpine AS build
WORKDIR /app
COPY package.json ./package.json
COPY dashboard/package.json dashboard/package-lock.json dashboard/
RUN npm ci --prefix dashboard --no-audit --no-fund
COPY dashboard dashboard
RUN npm --prefix dashboard run build

FROM nginx:1.29-alpine
COPY dashboard/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dashboard/dist /usr/share/nginx/html
EXPOSE 80
