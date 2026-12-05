import json
from pathlib import Path

import requests


## Exceptions
class GitHubAPIError(Exception):
    pass

class RepoNotFound(GitHubAPIError):
    pass
class ForbiddenRequest(GitHubAPIError):
    pass
class RateLimit(GitHubAPIError):
    pass
class ServerError(GitHubAPIError):
    pass
class GatewayError(GitHubAPIError):
    pass

## get the current version by checking a JSON.
def read_version(file):
    with open(file, "r", encoding='utf-8') as f:
        data = json.load(f)
        return data['app']['version']
    
## main Class.
class Updater:

    def __init__(self, repo_name, repo_owner, current_version):
        self.repo_name = repo_name
        self.repo_owner = repo_owner
        self.repo_url = f"https://api.github.com/repos/{repo_owner}/{repo_name}/releases"

        self.current_version = current_version

    ## gets information about the given repo.
    def get_repo(self):
        try:
            response = requests.get(
                self.repo_url,
                headers={"Accept": "application/vnd.github+json",
                        "User-Agent": "Vebiora-updater/0.1",
                        "X-Github-Api-Version": "2022-11-28"}
            )

            if response.status_code == 200:
                data = response.json()

                return data
                
                    

            ## error Hendling
            if response.status_code == 404:
                raise RepoNotFound(f"Error: Repo '{self.repo_owner}/{self.repo_name}' does not exist.")
            elif response.status_code == 403:
                raise ForbiddenRequest("Error: Github has forbidden this request.")
            elif response.status_code == 429:
                raise RateLimit("Error: Rate limit reached for Github.")
            elif response.status_code == 500:
                raise ServerError("Error: Github has an Internal Server Error.")
            elif response.status_code == 502:
                raise GatewayError("Error: Bad Gateway.")
            elif response.status_code == 503:
                raise ServerError("Error: Service Unavailable.")
            elif response.status_code == 504:
                raise GatewayError("Error: Github Gateaway timeout.")

            if not response.ok:
                raise GitHubAPIError(
                    f"GitHub API returned HTTP {response.status_code}: "
                    f"{response.text}"
                )

        except IndexError:
            raise IndexError("Error: number out of Index.")
        except TimeoutError:
            raise TimeoutError("Error: Github timed out.")

    def ConvertVersion(self, version) ->  int:
        release_values = {
            "alpha": 100,
            "beta": 200,
            "rc": 300,
            "dev": 400,
            "pre": 500,
        }

        
        if '-' in version:
            version, prerelease = version.split('-', 1)
            release = release_values.get(prerelease.lower())

            if release is None:
                raise ValueError("Error: Unknown prerelease version.")
        else:
            release = 900

        if len(version.split('.')) != 3:
            raise ValueError("Error: Invalid version format.")

        major, minor, patch = map(int, version.split('.'))

        if not (0 <= major <= 1000):
            raise ValueError("Error: Major is out of range.")
        if not (0 <= minor <= 1000):
            raise ValueError("Error: Minor is out of range.")
        if not (0 <= patch <= 1000):
            raise ValueError("Error: Patch is out of range.")

        return major * 1_000_000_000 + minor * 1_000_000 + patch * 1_000 + release

    def CompareVersions(self, allow_prereleases=False):
        value_versions = [] 

        github = self.get_repo()

        for releases in github:
            if releases.get("draft"):
                continue

            if not allow_prereleases and releases.get("prerelease"):
                continue
            
            tag = releases.get("tag_name", "").lstrip('v')

            if tag:    
                value_versions.append([tag, self.ConvertVersion(tag)])

        if not value_versions:
            return self.current_version

        latest_version = max(value_versions, key=lambda x: x[1])
        current_version = self.current_version

        if latest_version[1] > self.ConvertVersion(current_version):
            return latest_version[0]

        return current_version
 
up = Updater("vebiora", "Vebiora", str(read_version(Path(__file__).resolve().parent.parent.parent / "data" / "conf" / "settings.json")))
print(up.CompareVersions())