from django.db import connection
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import Gift
from .serializers import BudgetSerializer, GiftFiltersSerializer, GiftSerializer


FILTER_PARAMETERS = [
    OpenApiParameter("search", str, description="Поиск подстроки в названии, получателе и поводе без учёта регистра."),
    OpenApiParameter("recipient", str, description="Получатель: точное совпадение без учёта регистра."),
    OpenApiParameter("status", str, enum=["planned", "bought", "given"]),
]


def filtered_gifts(params):
    unknown = set(params) - {"search", "recipient", "status"}
    if unknown:
        raise serializers.ValidationError({key: "Неизвестный параметр." for key in sorted(unknown)})
    filters = GiftFiltersSerializer(data=params)
    filters.is_valid(raise_exception=True)
    data = filters.validated_data
    queryset = Gift.objects.all()
    if data.get("search"):
        # SQLite LIKE не приводит кириллицу к нижнему регистру.
        term = data["search"].casefold()
        ids = [row["id"] for row in queryset.values("id", "name", "recipient", "occasion")
               if any(term in row[field].casefold() for field in ("name", "recipient", "occasion"))]
        queryset = queryset.filter(id__in=ids)
    if data.get("recipient"):
        recipient = data["recipient"].casefold()
        ids = [row["id"] for row in queryset.values("id", "recipient") if row["recipient"].casefold() == recipient]
        queryset = queryset.filter(id__in=ids)
    if data.get("status"):
        queryset = queryset.filter(status=data["status"])
    return queryset


@extend_schema(tags=["Подарки"])
class GiftViewSet(viewsets.ModelViewSet):
    serializer_class = GiftSerializer
    queryset = Gift.objects.all()
    http_method_names = ["get", "post", "put", "patch", "delete", "head", "options"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Gift.objects.none()
        if self.action == "list":
            return filtered_gifts(self.request.query_params)
        return Gift.objects.all()

    @extend_schema(parameters=FILTER_PARAMETERS, description="Список подарков от новых к старым. Фильтры объединяются условием И.")
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)


@extend_schema(tags=["Бюджет"], parameters=FILTER_PARAMETERS, responses=BudgetSerializer, description="Бюджет выбранных подарков. Осталось купить — стоимость planned; куплено — bought и given. Суммы в копейках.")
@api_view(["GET"])
def summary(request):
    # Одна выборка обеспечивает согласованность сумм и счётчиков ответа.
    rows = list(filtered_gifts(request.query_params).values("price_kopecks", "status"))
    return Response({
        "count": len(rows),
        "total_kopecks": sum(row["price_kopecks"] for row in rows),
        "remaining_kopecks": sum(row["price_kopecks"] for row in rows if row["status"] == "planned"),
        "purchased_kopecks": sum(row["price_kopecks"] for row in rows if row["status"] in {"bought", "given"}),
        "planned_count": sum(row["status"] == "planned" for row in rows),
        "bought_count": sum(row["status"] == "bought" for row in rows),
        "given_count": sum(row["status"] == "given" for row in rows),
    })


class HealthSerializer(serializers.Serializer):
    status = serializers.CharField()


@extend_schema(tags=["Состояние"], responses={200: HealthSerializer, 503: HealthSerializer})
@api_view(["GET"])
def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1 FROM gifts_gift LIMIT 1")
    except Exception:
        return Response({"status": "not_ready"}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
    return Response({"status": "ready"})
