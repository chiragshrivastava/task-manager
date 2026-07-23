from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, viewsets
from rest_framework.permissions import IsAuthenticated

from .models import Task
from .serializers import TaskSerializer


class TaskViewSet(viewsets.ModelViewSet):
    """
    Full CRUD for Task. Requires a valid JWT access token
    (Authorization: Bearer <token>).

    Query params:
    - ?status=Pending|In Progress|Completed  -> filter by status
    - ?search=some text                      -> search by title
    - ?ordering=due_date | -due_date | created_at | -created_at
    """

    queryset = Task.objects.all()
    serializer_class = TaskSerializer
    permission_classes = [IsAuthenticated]

    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["status"]
    search_fields = ["title"]
    ordering_fields = ["due_date", "created_at", "title"]
    ordering = ["-created_at"]
