## imports
import json
import sys
import threading
from pathlib import Path

import requests

## from imports
if __package__:
    from ..utils.animation import thinking_animation
else:
    ## Support running this file directly, when Python has no package context.
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
    from app.utils.animation import thinking_animation

## path construction
config_path = Path(__file__).resolve().parent.parent.parent / "data" / "conf"

## Functions
apis = {}


## load files
with open(config_path / "settings.json", "r") as f:
    setting_data = json.load(f)
with open(config_path / "prompt" / "system.md", "r") as f:
    system_prompt = f.read()
with open(config_path / "API.json", "r") as f:
    apis_data = json.load(f)

## checks if provider settings are available
def _is_provider_available(config):
    if not isinstance(config, dict):
        return False

    if not config.get("base_url") or not config.get("model"):
        return False

    if not config.get("api_key_required", True):
        return True

    api_key = config.get("api_key")
    return isinstance(api_key, str) and bool(api_key.strip()) and api_key.strip() != "YourKeyHere"


## brain class
class Brain:
    def __init__(self, short_memory, logger):
        self.short_memory = short_memory
        self.logger = logger
        self.mode = "default" ## Sets the default mode
        self.base_url = None 
        self.api_key = None ## gets api key
        self.model = None ## Gets model

    ## sets and gets the provider's settings
    def _set_provider(self, provider):
        config = apis_data['providers'][provider]

        self.base_url = config['base_url']
        self.model = config['model']
        self.api_key = config.get("api_key")

        setting_data['agent']['provider'] = provider

    ## change the api by checking if api is available in API.json.
    def Change_api(self):
        available_apis = [
            provider
            for provider, config in apis_data["providers"].items()
            if _is_provider_available(config)
        ]

        print("\n[Mode:api]" + "-" * 45)
        print("Available:", available_apis)

        if not available_apis:
            self.logger.error(f"No providers are configured. Check {config_path / 'API.json'}.")
            return None
        
        selected_provider = input("Select provider: ").strip()
        print("-" * 55) 
        
        

        if selected_provider not in available_apis:
            self.logger.error("Provider not found or API key missing.")
            return None

        self._set_provider(selected_provider)

        with open(config_path / 'settings.json', "w", encoding='utf-8') as f:
            json.dump(setting_data, f, indent=4)

        self.logger.debug("Changed API provider to %s", selected_provider)
        return selected_provider
        

    ## changes the mode of ask
    def change_modes(self,mode = "default"):
        modes_list = setting_data['agent']['Mode_settings'] ## gets the modes lists from settings

        print("\n[Mode:Change]" + "-" * 42)
        print("Received:", repr(mode))    
        print("Available:", list(modes_list.keys()))

        ## sets the mode to the default mode if the mode doesn't exits
        if mode not in modes_list:
            print(f"Error: We didn't find {mode}")
            mode = "default"

        ## if the mode exists then passes the mode down
        self.mode = mode
        print(f"Info: mode '{self.mode}' has been successfully set.")
        print("-" * 55)
        return mode

    ## converts raw data in json style
    def convert_data(self, content):
        if isinstance(content, bytes):
            content = content.decode('utf-8', errors="replace")

        content = content.strip()

        if not content or content.startswith(":"):
            return None

        if content.startswith("data:"):
            content = content.removeprefix("data: ").strip()

        if content == "[DONE]":
            return None

        try:
            return json.loads(content)
        except json.JSONDecodeError:
            self.logger.warning("Invalid SSE JSON seseved: %s", content[:300])
            return None

    ## takes a request with specific settings and act like modes
    def Ask(self, user_input, on_chunk=None):
        if not self.base_url:
            provider = setting_data['agent'].get("provider", "none")

            if provider not in apis_data['providers']:
                provider = self.Change_api()

                if not provider:
                    raise RuntimeError("No API provider selected.")

            else:
                self._set_provider(provider)

        if (
            apis_data["providers"][setting_data["agent"]["provider"]].get("api_key_required", True)
            and (
                not isinstance(self.api_key, str)
                or not self.api_key.strip()
                or self.api_key.strip() == "YourKeyHere"
            )
        ):
            raise RuntimeError("A  valid API key is required.")
        
        self.logger.debug("getting request data from settings")
        self.logger.debug(f"Brain called a request with mode={self.mode}")
        
        mode = self.mode ## we get the passed mode

        ## gets settings for the passed mode
        settings = setting_data['agent']['Mode_settings'][mode]

        ## makes a animation for thinking
        stop_animation = threading.Event() ## this makes the animation to stop
        thinking_thread = threading.Thread(
                target=thinking_animation,
                args=(stop_animation,) )
        
        thinking_thread.start() ## starts the thinking animation
        try:
            self.short_memory.Add({"role": "user", "content": user_input}) ## ads user content so the ai will remember
            ## makes a request with the settings of the selected mode, then returns the answer.
            with requests.post(
                self.base_url,
                headers={
                    **({"Authorization": f"Bearer {self.api_key}"}
                       if self.api_key
                       else {}
                       )
                },
                
                json={
                    "stream": True,
                    "model": self.model,
                    "messages":[
                        {
                            "role": "system",
                            "content": system_prompt
                            
                        },
                        *self.short_memory.load()
                    ],
                    "temperature": settings["temperature"],
                    "max_tokens": settings["max_tokens"],
                    "effort": settings["effort"],
                    "top_p": settings["top_p"],
                    "top_k": settings["top_k"],
                    "min_p": settings["min_p"],
                    "repeat_penalty": settings["repeat_penalty"],
                    "extra_body": {"chat_template_kwargs": {"enable_thinking": settings["thinking"]}},
                },
                stream=True,
                timeout=(3, 120) ## error-free for 3 server erros. error-free between data with 2 minutes timer.
            ) as response:

                sections = []
                reasoning_sections = []

            
                response.raise_for_status() ## gets the web status
                for content in response.iter_lines():
                    if not content:
                        continue

                    data = self.convert_data(content)

                    if data is None:
                        if content.strip() == b"data: [DONE]":
                            break
                        continue

                    if "error" in data:
                        error  = data["error"]
                        raise RuntimeError("LLM server error: %s", error)

                    choices = data.get("choices")

                    if not choices:
                        self.logger.debug("SSE event without choices: %s", data)

                    for choice in choices:

                        delta = choice.get("delta") or {}

                        text = delta.get('content')

                        reasoning = delta.get('reasoning_content')
                        
                        # print(self.convert_data(content)) ## this is for debugging
                        
                        if text:
                            sections.append(text)

                            if on_chunk:
                                on_chunk(text)

                        if reasoning:
                            reasoning_sections.append(reasoning)

                
                self.short_memory.Add({"role": "assistant", "content": "".join(sections)}) ## ads it's own content so the ai will remember what he said

            return {
                "answer": "".join(sections),
                "selections": sections,
                "reasoning_content": "".join(reasoning_sections),
            }
                
            

        except requests.exceptions.Timeout as e:
                    self.logger.error("AI request time out.")
                    raise TimeoutError("The AI service timed out. Please try again.") from e
        
        except requests.exceptions.ConnectionError as e:
            self.logger.error("Could not connect to AI service (provider='%s', endpoint='%s'): %s", setting_data['agent']['provider'], self.base_url, e)
            raise RuntimeError(f"Unable to connect to the AI service ({setting_data['agent']['provider']})."
                               "Check internet connetion and API endpoint")

        except requests.exceptions.HTTPError as e:
            status = e.response.status_code if e.response is not None else "unknown"
            self.logger.critical("AI service returned an HTTP error (provider='%s', status='%s')", setting_data['agent']['provider'], status)
            raise RuntimeError(f"The AI service returned an HTTP error ({status}).") from e
 
        finally:
            stop_animation.set()
            thinking_thread.join()
            self.logger.debug("Brain added user_input in memory")
            self.logger.debug(f"Received response with model={self.model}")
            self.logger.debug("Brain added assistant content in memory\n")
           