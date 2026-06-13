# syntax=docker/dockerfile:1.7

FROM node:22-alpine AS blog-view-builder

ENV CI=true \
    HUSKY=0 \
    COREPACK_ENABLE_DOWNLOAD_PROMPT=0

WORKDIR /app/blog-view

RUN corepack enable && corepack prepare pnpm@10.33.0 --activate

COPY blog-view/ ./

RUN --mount=type=cache,target=/root/.local/share/pnpm/store \
    pnpm install --frozen-lockfile
RUN pnpm build


FROM node:22-alpine AS blog-cms-builder

ENV CI=true \
    HUSKY=0 \
    COREPACK_ENABLE_DOWNLOAD_PROMPT=0 \
    NODE_OPTIONS=--max-old-space-size=8192

WORKDIR /app/blog-cms

RUN corepack enable && corepack prepare pnpm@10.33.0 --activate

COPY blog-cms/ ./

RUN --mount=type=cache,target=/root/.local/share/pnpm/store \
    pnpm install --frozen-lockfile
RUN pnpm build:tdesign


FROM nginx:stable-alpine AS runtime

COPY deploy/nginx/default.conf /etc/nginx/conf.d/default.conf
COPY --from=blog-view-builder /app/blog-view/dist/ /usr/share/nginx/html/
COPY --from=blog-cms-builder /app/blog-cms/apps/web-tdesign/dist/ /usr/share/nginx/html/admin/

EXPOSE 80
