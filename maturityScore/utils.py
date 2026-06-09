import requests

def is_repo_owner(repo_url, github_username):
    try:
        parts = repo_url.rstrip("/").split("/")
        owner = parts[-2]
        return owner.lower() == github_username.lower()
    except:
        return False