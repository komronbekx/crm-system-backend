from rest_framework import serializers


class BulkLessonGenerateSerializer(serializers.Serializer):
    group_id = serializers.UUIDField()
    start_date = serializers.DateField()
    end_date = serializers.DateField()
    weekdays = serializers.ListField(
        child=serializers.IntegerField(min_value=0, max_value=6),
        allow_empty=False,
    )
    start_time = serializers.TimeField()
    end_time = serializers.TimeField()


class BulkLessonGenerateResultSerializer(serializers.Serializer):
    created_count = serializers.IntegerField()
    skipped_count = serializers.IntegerField()
