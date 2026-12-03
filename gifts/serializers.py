from rest_framework import serializers

from .models import Gift


class GiftSerializer(serializers.ModelSerializer):
    class Meta:
        model = Gift
        fields = ["id", "name", "recipient", "occasion", "price_kopecks", "status", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]

    def to_internal_value(self, data):
        if isinstance(data, dict):
            unknown = set(data) - set(self.fields)
            if unknown:
                raise serializers.ValidationError({key: "Неизвестное поле." for key in sorted(unknown)})
            if "price_kopecks" in data and (isinstance(data["price_kopecks"], bool) or not isinstance(data["price_kopecks"], int)):
                raise serializers.ValidationError({"price_kopecks": "Ожидается целое число копеек."})
        return super().to_internal_value(data)


class GiftFiltersSerializer(serializers.Serializer):
    search = serializers.CharField(required=False, allow_blank=True, max_length=200)
    recipient = serializers.CharField(required=False, allow_blank=True, max_length=100)
    status = serializers.ChoiceField(required=False, choices=Gift.Status.choices)


class BudgetSerializer(serializers.Serializer):
    count = serializers.IntegerField()
    total_kopecks = serializers.IntegerField()
    remaining_kopecks = serializers.IntegerField()
    purchased_kopecks = serializers.IntegerField()
    planned_count = serializers.IntegerField()
    bought_count = serializers.IntegerField()
    given_count = serializers.IntegerField()
