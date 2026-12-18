class BookingListView(ListAPIView):
    serializer_class = BookingSerializer

    def get_queryset(self):
        # Optimize single-valued FK and M2M relations before serialization
        return (
            Booking.objects.select_related("customer")
            .prefetch_related("tags")
        )