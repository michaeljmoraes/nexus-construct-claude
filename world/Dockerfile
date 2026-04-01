FROM node:20-slim
WORKDIR /app

# Dependências nativas para canvas (necessário pelo prismarine-viewer)
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 make g++ \
    libcairo2-dev libpango1.0-dev libjpeg-dev libgif-dev librsvg2-dev \
    && rm -rf /var/lib/apt/lists/*

COPY world/package.json .
RUN npm install --omit=dev

COPY world/ .

# Fix prismarine-viewer bugs for Minecraft 1.18+ worlds (negative Y coordinates)
# 1. Camera never initializes when bot.y < 0
RUN sed -i 's/t\.y>0&&s&&/s\&\&/' /app/node_modules/prismarine-viewer/public/index.js
# 2. Section dirty loop starts at y=0, misses blocks at y=-64 to y=-1
RUN sed -i 's/for(let i=0;i<256;i+=16)/for(let i=-64;i<320;i+=16)/g' /app/node_modules/prismarine-viewer/public/index.js
# 3. Worker section check uses negative array index for negative Y sections
RUN sed -i 's/i&&i\.sections\[Math\.floor(a\/16)\]/i\&\&i.sections[Math.floor(a\/16)+(i.co||0)]/g' /app/node_modules/prismarine-viewer/public/worker.js

ENV NODE_ENV=production
EXPOSE 8200
EXPOSE 8201
EXPOSE 8202

CMD ["node", "world_server.js"]
