from starlette.middleware.base import BaseHTTPMiddleware


# Middleware customizado para adicionar o header Private Network Access
class PrivateNetworkAccessMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        # # Se for uma requisição OPTIONS (preflight)
        # if request.method == "OPTIONS":
        #     # Verifica se o navegador está solicitando acesso à rede privada
        #     if request.headers.get("Access-Control-Request-Private-Network") == "true":
        #         response = await call_next(request)
        #         response.headers["Access-Control-Allow-Private-Network"] = "true"
        #         return response

        response = await call_next(request)

        # Adiciona o header para todas as respostas
        # if request.headers.get("Access-Control-Request-Private-Network") == "true":
        response.headers["Access-Control-Allow-Private-Network"] = "true"

        return response
