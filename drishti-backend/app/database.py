from os import getenv

from supabase import Client, create_client


def get_supabase_client() -> Client:
    url = getenv("SUPABASE_URL")
    key = getenv("SUPABASE_KEY")

    if not url or not key:
        raise RuntimeError("Set SUPABASE_URL and SUPABASE_KEY before connecting.")

    return create_client(url, key)