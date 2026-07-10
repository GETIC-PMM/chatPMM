from src.conf.env import get_configs

configs = get_configs()


async def verificar_app_origem(app_origem):
    uuid_chat_tcu = configs.AUTHORIZATED_FRONTENDS.get_list
    if app_origem in uuid_chat_tcu:
        return [str(item) for item in uuid_chat_tcu]
    else:
        return [str(app_origem)]
