from datetime import datetime, timedelta, timezone

# Horário de Brasília (UTC-3). O servidor da internet usa outro fuso (UTC),
# por isso a data de hoje é calculada aqui, e não no banco.
FUSO_BRASIL = timezone(timedelta(hours=-3))


def hoje():
    return datetime.now(FUSO_BRASIL).date()
