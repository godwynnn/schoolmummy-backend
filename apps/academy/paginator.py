from rest_framework.pagination import LimitOffsetPagination


class CustomSchoolPagination(LimitOffsetPagination):
    default_limit=6
    max_limit=12
    # limit_query_param='limit'
    # offset_query_param='offset'