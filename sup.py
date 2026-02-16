from prefect.blocks.system import Secret

if __name__ == "__main__":
    # 1) URL du projet Supabase (Settings > API > Project URL)
    supabase_url = Secret(value="https://votpkydxswwtdvivxbft.supabase.co")
    supabase_url.save("supabase-url", overwrite=True)

    # 2) Clé API Supabase (Settings > API > Project API keys)
    #    -> de préférence la clé "service_role" (back-end uniquement)
    supabase_key = Secret(value="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InZvdHBreWR4c3d3dGR2aXZ4YmZ0Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NzA2NTUxOTQsImV4cCI6MjA4NjIzMTE5NH0.lGs4ulUfgSwgIQfC3CPfN_rgxbiL36K4dMbTNeEnjog")
    supabase_key.save("supabase-api-key", overwrite=True)

    print("✅ Blocs 'supabase-url' et 'supabase-api-key' créés.")