# Texto Unicode incompleto

Um caractere incompleto não pode chegar ao relatório e causar uma falha durante a escrita.

- Rejeitar sequências Unicode incompletas nos campos textuais lidos pela consulta.
- Para uma seleção inválida, a CLI encerra com código 2 e mensagem clara, sem traceback nem JSON/CSV parcial.
- Preservar texto Unicode válido, inclusive acentos e caracteres fora do plano básico.
