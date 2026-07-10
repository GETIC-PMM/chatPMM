# syntax=docker/dockerfile:1

# ---- Estágio 1: build do bundle com Vite ----
FROM node:20-alpine AS build
WORKDIR /app

# Instala dependências de forma reprodutível a partir do lockfile
COPY package.json package-lock.json ./
RUN npm ci

# Copia o restante do código e builda (modo production -> usa .env.production)
COPY . .
# Eleva o heap do Node: o build é grande (~15k módulos) + sourcemaps e estoura os ~2GB padrão
ENV NODE_OPTIONS=--max-old-space-size=4096
RUN npm run build

# ---- Estágio 2: servidor estático com nginx ----
FROM nginx:stable-alpine
EXPOSE 80

# Timezone do Brasil
RUN apk add -U tzdata && cp /usr/share/zoneinfo/Brazil/East /etc/localtime

# Configuração do nginx (SPA + /health) e artefatos do build
COPY nginx/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/build /usr/share/nginx/html
