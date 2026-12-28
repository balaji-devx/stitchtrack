FROM node:22-alpine AS build

WORKDIR /app/apps/web
COPY apps/web/package.json ./
RUN npm install
COPY apps/web ./
ARG VITE_API_BASE_URL=http://localhost:8000/api/v1
ARG VITE_APP_TIMEZONE=Asia/Kolkata
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL
ENV VITE_APP_TIMEZONE=$VITE_APP_TIMEZONE
RUN npm run build

FROM nginx:1.27-alpine
COPY infra/docker/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/apps/web/dist /usr/share/nginx/html
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
