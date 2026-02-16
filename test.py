from prefect.blocks.system import Secret
from supabase import create_client

# Charger URL + clé depuis les blocs que tu as créés avec sup.py
url_block = Secret.load("supabase-url")
key_block = Secret.load("supabase-api-key")

SUPABASE_URL = url_block.get()
SUPABASE_KEY = key_block.get()

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

row = {
    "nom": "VilleTest",
   
}

res = supabase.table("villes").insert([row]).execute()
print("data:", res.data)
print("error:", res.error)