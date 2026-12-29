import csv

from django.http import HttpResponse
from rest_framework.response import Response
from rest_framework.views import APIView

from users.permissions import IsSuperUser
from .models import Application
from .reports import build_report, filtered_rows


class ReportView(APIView):
    permission_classes = [IsSuperUser]  # personal data: not every approved (staff) user

    def get(self, request):
        queryset = Application.objects.all()
        return Response(build_report(filtered_rows(queryset, request.query_params),
                                     filtered_rows(queryset, {})))


def safe(value):
    """Stop applicant text being run as a spreadsheet formula."""
    if isinstance(value, str) and value.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value
    return value


class ReportExportView(APIView):
    permission_classes = [IsSuperUser]

    def get(self, request):
        rows = filtered_rows(Application.objects.all(), request.query_params)
        header = list(rows[0]) if rows else ["No applications match these filters"]
        table = [header] + [[safe(v) for v in r.values()] for r in rows]
        if request.query_params.get("type") == "xlsx":
            from openpyxl import Workbook
            book = Workbook()
            sheet = book.active
            sheet.title = "Applications"
            for line in table:
                sheet.append(line)
            response = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
            response["Content-Disposition"] = 'attachment; filename="applications.xlsx"'
            book.save(response)
            return response
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="applications.csv"'
        response.write("\ufeff")
        csv.writer(response).writerows(table)
        return response
