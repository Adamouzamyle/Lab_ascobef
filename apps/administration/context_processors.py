from django.db.utils import OperationalError, ProgrammingError

from .models import LabSettings


def lab(request):
    try:
        return {"lab": LabSettings.load()}
    except (OperationalError, ProgrammingError):
        return {"lab": None}
