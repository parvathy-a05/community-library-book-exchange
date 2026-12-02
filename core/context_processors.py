from borrowing.models import BookRequest


def nav_counts(request):
    """Number of pending requests shown as a badge in the navigation bar."""
    if request.user.is_authenticated:
        return {
            "nav_incoming_pending": BookRequest.objects.filter(
                owner=request.user, status=BookRequest.Status.PENDING
            ).count()
        }
    return {"nav_incoming_pending": 0}
