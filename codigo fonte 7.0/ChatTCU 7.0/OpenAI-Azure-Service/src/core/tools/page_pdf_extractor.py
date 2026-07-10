import json

import fitz  # PyMuPDF


class PdfPageExtractor:
    def clean_json_from_response(self, text: str) -> str:
        import re

        # Remove blocos ```json ... ```
        text = re.sub(r"```json\s*([\s\S]*?)\s*```", r"\1", text, flags=re.IGNORECASE)
        # Remove blocos ``` ... ```
        text = re.sub(r"```[\s\S]*?```", "", text)
        # Remove aspas simples ou duplas extras
        text = text.strip().strip("'\"")
        return text.strip()

    async def extract_page_numbers_from_comment(
        self, client, comment_text: str, total_pages: int | None = None
    ) -> list[int] | None:
        if not comment_text or not comment_text.strip():
            return None

        prompt = (
            "Extraia todas as referências a páginas do texto abaixo.\n"
            "Considere números associados a 'page', 'pages', 'página', 'páginas', 'pg.', 'pgs.', 'pp.'.\n"
            "Considere intervalos indicados por: 'i', 'até','a', 'to', 'and', '-', '–', '—', 'e'.\n"
            "Por exemplo:\n"
            '  \'p 1 a 7\' → {"pages": [1,2,3,4,5,6,7 ], "open_intervals": []}\n'
            '  \'pages 44 i 50\' → {"pages": [44, 50], "open_intervals": []}\n'
            '  \'pg. 10 até 12\' → {"pages": [10, 11, 12], "open_intervals": []}\n'
            '  \'pp. 22 to 30\' → {"pages": [22, 23, 24, 25, 26, 27, 28, 29, 30], "open_intervals": []}\n'
            '  \'page 10 and following\' → {"pages": [], "open_intervals": [10]}\n'
            '  \'página 15 e seguintes\' → {"pages": [], "open_intervals": [15]}\n'
            'Retorne SOMENTE o JSON no formato: {"pages": [...], "open_intervals": [...]}\n'
            'Se não encontrar referência, retorne {"pages": [], "open_intervals": []}\n'
            f"Texto: {comment_text.strip()}\n"
        )

        from google.genai import types

        contents = [types.Content(role="user", parts=[types.Part(text=prompt)])]

        try:
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=contents,
                config=types.GenerateContentConfig(
                    temperature=1,
                    max_output_tokens=2048,
                ),
            )

            def extract_text_from_response(response):
                if not response.candidates:
                    return ""

                candidate = response.candidates[0]

                if hasattr(candidate, "text") and candidate.text:
                    return candidate.text

                content = getattr(candidate, "content", None)
                if content and content.parts:
                    part = content.parts[0]
                    if hasattr(part, "text") and part.text:
                        return part.text

                return ""

            raw_text = extract_text_from_response(response).strip()

            # Tentar parsear JSON
            cleaned_text = self.clean_json_from_response(raw_text)
            data = json.loads(cleaned_text)

            pages = set(data.get("pages", []))
            open_intervals = data.get("open_intervals", [])

            # Expandir intervalos abertos localmente
            if total_pages is not None:
                for start_page in open_intervals:
                    if isinstance(start_page, int) and 1 <= start_page <= total_pages:
                        pages.update(range(start_page, total_pages + 1))
            else:
                # Se não tem total_pages, só adiciona o start_page isolado
                for start_page in open_intervals:
                    if isinstance(start_page, int):
                        pages.add(start_page)

            if not pages:
                return None

            return sorted(pages)

        except Exception as e:
            print(f"Erro ao chamar LLM ou processar resposta: {e}")
            return None

    async def extract_pages_pdf_by_comment(
        self, client, pdf_bytes: bytes, comment_text: str
    ) -> bytes:
        """
        Recebe o PDF original em bytes e o comentário, extrai páginas mencionadas no comentário via LLM,
        e retorna um novo PDF contendo somente essas páginas. Se não houver páginas mencionadas,
        retorna o PDF original.

        Args:
            client: Cliente para chamada ao LLM.
            pdf_bytes: Bytes do PDF original.
            comment_text: Texto do comentário para extrair páginas.

        Returns:
            Bytes do PDF resultante (filtrado ou original).
        """
        # Abrir PDF original para obter número total de páginas
        pdf_doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        num_pages = pdf_doc.page_count

        # 1. Extrair páginas do comentário via LLM
        pages = await self.extract_page_numbers_from_comment(
            client, comment_text, total_pages=num_pages
        )

        # Se não houver páginas específicas, retorna o PDF original
        if not pages:
            pdf_doc.close()
            return pdf_bytes

        # 2. Abrir PDF original com PyMuPDF (reabertura para garantir estado limpo)
        pdf_doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        num_pages = pdf_doc.page_count

        # 3. Filtrar páginas válidas (1-based)
        valid_pages = sorted(set(p for p in pages if 1 <= p <= num_pages))
        if not valid_pages:
            # Nenhuma página válida, retorna original
            pdf_doc.close()
            return pdf_bytes

        # 4. Criar novo documento PDF e copiar páginas filtradas
        # documento vazio
        new_pdf = fitz.open()

        for page_num in valid_pages:
            # PyMuPDF usa índice 0-based
            new_pdf.insert_pdf(pdf_doc, from_page=page_num - 1, to_page=page_num - 1)

        pdf_doc.close()

        # 5. Salvar novo PDF em bytes
        filtered_pdf_bytes = new_pdf.tobytes()
        new_pdf.close()

        return filtered_pdf_bytes
