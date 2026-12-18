
from django.http import JsonResponse
from django.shortcuts import render
from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.authentication import TokenAuthentication
from rest_framework.authtoken.views import obtain_auth_token
from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes,
    action,
)
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet
from rest_framework.filters import SearchFilter, OrderingFilter

from django_filters.rest_framework import DjangoFilterBackend

from .models import Product
from .permissions import ProductPermission
from .serializers import ProductSerializer


class ProductViewSet(ModelViewSet):

    queryset = Product.objects.select_related(
        "category", "supplier", "created_by"
    ).order_by("id")

    serializer_class = ProductSerializer
    authentication_classes = [TokenAuthentication]
    permission_classes = [ProductPermission]

    filter_backends = [
        DjangoFilterBackend,
        SearchFilter,
        OrderingFilter,
    ]

    filterset_fields = {
        "category": ["exact"],
        "supplier": ["exact"],
        "price": ["gte", "lte"],
        "stock": ["exact", "gte", "lte"],
    }

    search_fields = ["name", "sku"]

    ordering_fields = ["price", "stock", "created_at"]

    ordering = ["id"]

    def get_queryset(self):
        queryset = super().get_queryset()

        if self.action == "list":
            creator = self.request.query_params.get("creator")

            if creator:
                queryset = queryset.filter(
                    created_by__username__icontains=creator
                )

        return queryset
    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @action(detail=False, methods=["get"], url_path="recently-added")
    def recently_added(self, request):

        products = Product.objects.order_by("-created_at")

        serializer = self.get_serializer(products, many=True)

        return Response(serializer.data)


login_view = obtain_auth_token

@api_view(["POST"])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def logout_view(request):

    request.auth.delete()

    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def signup_view(request):

    username = request.data.get("username")
    password = request.data.get("password")

    if not username or not password:
        return Response(
            {"error": "Username and password are required"},
            status=status.HTTP_400_BAD_REQUEST
        )

    if User.objects.filter(username=username).exists():
        return Response(
            {"error": "Username already exists"},
            status=status.HTTP_400_BAD_REQUEST
        )

    User.objects.create_user(
        username=username,
        password=password
    )

    return Response(
        {"message": "User created successfully"},
        status=status.HTTP_201_CREATED
    )


def low_stock_list(request):

    if request.method != "GET":
        response = JsonResponse(
            {"error": "Method not allowed"},
            status=405
        )
        response["Allow"] = "GET"
        return response

    products = list(
        Product.objects.filter(stock__lt=100).values(
            "id", "name", "stock"
        )
    )

    return JsonResponse({"low_stock": products})

def product_list_html(request):

    return render(
        request,
        "inventory/product_list.html",
        {"products": Product.objects.all()},
    )
