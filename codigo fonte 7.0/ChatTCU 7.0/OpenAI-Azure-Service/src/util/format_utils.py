def format_message_content(content: str | list) -> str | list:
    """Formata o conteúdo da mensagem para escapar chaves."""

    if isinstance(content, str):
        return content.replace("{", "{{").replace("}", "}}")

    if isinstance(content, list):
        new_content = []
        for item in content:
            if isinstance(item, str):
                new_content.append(item.replace("{", "{{").replace("}", "}}"))
            elif isinstance(item, dict):
                new_item = {}
                for k, v in item.items():
                    if isinstance(v, str):
                        new_item[k] = v.replace("{", "{{").replace("}", "}}")
                    else:
                        new_item[k] = v
                new_content.append(new_item)
            else:
                new_content.append(item)

        return new_content

    return content
