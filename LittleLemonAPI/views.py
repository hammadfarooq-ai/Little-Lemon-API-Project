from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser, AllowAny
from rest_framework.filters import OrderingFilter, SearchFilter
from django.contrib.auth.models import User, Group
from django.shortcuts import get_object_or_404
from django.db.models import Q
from decimal import Decimal

from .models import Category, MenuItem, Cart, Order, OrderItem
from .serializers import (
    CategorySerializer,
    MenuItemSerializer,
    CartSerializer,
    OrderSerializer,
    OrderItemSerializer,
    UserSerializer
)
from .permissions import IsManager, IsDeliveryCrew, IsCustomer


class CategoryViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Category model.
    - GET: All authenticated users can view
    - POST/PUT/PATCH/DELETE: Only managers and admins
    """
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsManager() | IsAdminUser()]
        return [IsAuthenticated()]


class MenuItemViewSet(viewsets.ModelViewSet):
    """
    ViewSet for MenuItem model.
    - GET: All authenticated users can view (with filtering, sorting, pagination)
    - POST/PUT/PATCH/DELETE: Only managers and admins
    """
    queryset = MenuItem.objects.all()
    serializer_class = MenuItemSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [OrderingFilter, SearchFilter]
    ordering_fields = ['price']
    search_fields = ['title', 'category__title']

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsManager() | IsAdminUser()]
        return [IsAuthenticated()]

    def get_queryset(self):
        queryset = MenuItem.objects.select_related('category').all()
        category = self.request.query_params.get('category', None)
        if category:
            queryset = queryset.filter(category__title__icontains=category)
        return queryset


class CartViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Cart model.
    - Only customers can access their own cart
    """
    serializer_class = CartSerializer
    permission_classes = [IsAuthenticated, IsCustomer]

    def get_queryset(self):
        return Cart.objects.filter(user=self.request.user).select_related('menuitem')

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        menuitem_id = serializer.validated_data['menuitem_id']
        quantity = serializer.validated_data['quantity']
        menuitem = get_object_or_404(MenuItem, id=menuitem_id)

        # Check if item already exists in cart
        cart_item, created = Cart.objects.get_or_create(
            user=request.user,
            menuitem=menuitem,
            defaults={
                'quantity': quantity,
                'unit_price': menuitem.price,
                'price': menuitem.price * quantity
            }
        )

        if not created:
            cart_item.quantity += quantity
            cart_item.price = cart_item.unit_price * cart_item.quantity
            cart_item.save()

        return Response(CartSerializer(cart_item).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['delete'])
    def menu_items(self, request):
        """
        Delete all items from the cart.
        """
        Cart.objects.filter(user=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class OrderViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Order model.
    - Customers: Can view their own orders and create orders
    - Managers: Can view all orders and assign delivery crew
    - Delivery Crew: Can view assigned orders and update status
    """
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.groups.filter(name='Manager').exists() or user.is_superuser:
            return Order.objects.prefetch_related('order_items__menuitem').all()
        elif user.groups.filter(name='Delivery Crew').exists():
            return Order.objects.filter(delivery_crew=user).prefetch_related('order_items__menuitem')
        else:
            return Order.objects.filter(user=user).prefetch_related('order_items__menuitem')

    def create(self, request, *args, **kwargs):
        """
        Create an order from cart items.
        Only customers can create orders.
        """
        if not IsCustomer().has_permission(request, self):
            return Response(
                {'detail': 'Only customers can create orders.'},
                status=status.HTTP_403_FORBIDDEN
            )

        cart_items = Cart.objects.filter(user=request.user)
        if not cart_items.exists():
            return Response(
                {'detail': 'Cart is empty.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Calculate total
        total = sum(item.price for item in cart_items)

        # Create order
        order = Order.objects.create(
            user=request.user,
            total=total,
            status=False
        )

        # Create order items from cart
        order_items = []
        for cart_item in cart_items:
            order_item = OrderItem.objects.create(
                order=order,
                menuitem=cart_item.menuitem,
                quantity=cart_item.quantity,
                unit_price=cart_item.unit_price,
                price=cart_item.price
            )
            order_items.append(order_item)

        # Clear cart
        cart_items.delete()

        serializer = self.get_serializer(order)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        """
        Update order (for managers to assign delivery crew, delivery crew to update status).
        """
        order = self.get_object()
        user = request.user

        if user.groups.filter(name='Manager').exists() or user.is_superuser:
            # Manager can assign delivery crew
            delivery_crew_id = request.data.get('delivery_crew_id')
            if delivery_crew_id:
                delivery_crew = get_object_or_404(User, id=delivery_crew_id)
                if not delivery_crew.groups.filter(name='Delivery Crew').exists():
                    return Response(
                        {'detail': 'User is not in Delivery Crew group.'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
                order.delivery_crew = delivery_crew
                order.save()
                return Response(OrderSerializer(order).data)

        elif user.groups.filter(name='Delivery Crew').exists():
            # Delivery crew can only update status
            if order.delivery_crew != user:
                return Response(
                    {'detail': 'You can only update orders assigned to you.'},
                    status=status.HTTP_403_FORBIDDEN
                )
            status_value = request.data.get('status')
            if status_value is not None:
                order.status = bool(status_value)
                order.save()
                return Response(OrderSerializer(order).data)

        return Response(
            {'detail': 'You do not have permission to update this order.'},
            status=status.HTTP_403_FORBIDDEN
        )

    def partial_update(self, request, *args, **kwargs):
        """
        Handle PATCH requests for partial updates.
        """
        return self.update(request, *args, **kwargs)


@api_view(['GET', 'POST'])
@permission_classes([IsManager | IsAdminUser])
def manager_users(request):
    """
    GET: List all managers
    POST: Assign user to Manager group
    """
    manager_group, _ = Group.objects.get_or_create(name='Manager')

    if request.method == 'GET':
        managers = User.objects.filter(groups=manager_group)
        serializer = UserSerializer(managers, many=True)
        return Response(serializer.data)

    elif request.method == 'POST':
        username = request.data.get('username')
        if not username:
            return Response(
                {'detail': 'Username is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        user = get_object_or_404(User, username=username)
        user.groups.add(manager_group)
        return Response(
            {'detail': f'User {username} added to Manager group.'},
            status=status.HTTP_201_CREATED
        )


@api_view(['DELETE'])
@permission_classes([IsManager | IsAdminUser])
def manager_user_detail(request, userId):
    """
    Remove user from Manager group.
    """
    manager_group = get_object_or_404(Group, name='Manager')
    user = get_object_or_404(User, id=userId)
    user.groups.remove(manager_group)
    return Response(
        {'detail': f'User {user.username} removed from Manager group.'},
        status=status.HTTP_200_OK
    )


@api_view(['GET', 'POST'])
@permission_classes([IsManager | IsAdminUser])
def delivery_crew_users(request):
    """
    GET: List all delivery crew members
    POST: Assign user to Delivery Crew group
    """
    delivery_crew_group, _ = Group.objects.get_or_create(name='Delivery Crew')

    if request.method == 'GET':
        delivery_crew = User.objects.filter(groups=delivery_crew_group)
        serializer = UserSerializer(delivery_crew, many=True)
        return Response(serializer.data)

    elif request.method == 'POST':
        username = request.data.get('username')
        if not username:
            return Response(
                {'detail': 'Username is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        user = get_object_or_404(User, username=username)
        user.groups.add(delivery_crew_group)
        return Response(
            {'detail': f'User {username} added to Delivery Crew group.'},
            status=status.HTTP_201_CREATED
        )


@api_view(['DELETE'])
@permission_classes([IsManager | IsAdminUser])
def delivery_crew_user_detail(request, userId):
    """
    Remove user from Delivery Crew group.
    """
    delivery_crew_group = get_object_or_404(Group, name='Delivery Crew')
    user = get_object_or_404(User, id=userId)
    user.groups.remove(delivery_crew_group)
    return Response(
        {'detail': f'User {user.username} removed from Delivery Crew group.'},
        status=status.HTTP_200_OK
    )

