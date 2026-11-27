import zoneinfo
from django.shortcuts import redirect
from django.utils.http import url_has_allowed_host_and_scheme


def safe_redirect_back(request, fallback, *args, **kwargs):
    """Redirect to POST `next` or `HTTP_REFERER` only if it targets the current host."""
    next_url = request.POST.get('next') or request.META.get('HTTP_REFERER')
    if next_url and url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return redirect(next_url)
    return redirect(fallback, *args, **kwargs)


def parse_int_param(value):
    """Parse a positive/integer query parameter safely, returning None if invalid."""
    if value is None:
        return None
    try:
        return int(str(value).strip())
    except (ValueError, TypeError):
        return None


def validate_timezone_name(value):
    """Return True if value is a valid IANA timezone name."""
    if not value or not isinstance(value, str):
        return False
    return value in zoneinfo.available_timezones()
