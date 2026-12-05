## imports
import json
from pathlib import Path

from prompt_toolkit import PromptSession

from app.core.assistant import Brain
from app.memory.short_memory import short_mem

## from imports
from app.utils.setups import build_parser, setup_logging


## path builder
def build_path(logger):
    base_dir = Path(__file__).resolve().parent
    setting_path = base_dir / "data" / "conf" / "settings.json" ## gets the path for the settings file
    
    try:
        with open(setting_path, 'r', encoding='utf-8') as f:
            setting_data = json.load(f)
            logger.debug("Got setting data")

        return setting_data
    
    except FileNotFoundError:
        logger.critical(f"Settings file not found: {setting_path}")
        raise

    except json.JSONDecodeError as e:
         logger.critical(f"Invalid JSON in settings file: {e}")
         raise

    except PermissionError:
          logger.critical("Permission denied while trying to get settings.")
          raise
    
    except OSError as e:
         logger.critical(f"Could not read settings file {e}")
         raise
    
    except Exception as e:  
        logger.error(f"Something happen: {e}")
        raise
    
## commands
switch = False ## switch for thinking cmd
    
## main
def main() -> None:

     ## if not api provider provided then run itself.
     if build_path(logger)['agent']['provider'] == "none":
                      logger.warning("The provider is none, we automatically started 'change_api'.")
                      brain.Change_api()

     while True:
        try:

            user_input = str(session.prompt("\nYou: ")).strip() ## gets user input
            
            if not user_input:
                 continue
            
            answer = brain.Ask(user_input=user_input, on_chunk=False)

            ## if thinking is on only then
            if switch:
                 print(f"\033[94mThinking:\033[0m {answer['reasoning_content']}") ## prints the reasoning_content

            print(f"\r\033[94mVebiora:\033[0m {answer['answer']}\n", flush=True) ## prints the answer

        except KeyboardInterrupt:
             logger.info("Application interrupted by user.")
             break
        except EOFError:
             logger.debug("Chat has been safe automatically.")
             short_memory.Save("Unexpected")
             logger.info("Input stream closed.")
             break
        except SystemExit:
             raise
        except Exception:
             logger.debug("Chat has been safe automatically.")
             short_memory.Save("Unexpected")
             logger.exception("An Unexpected error occurred.")
             print("\033[91mSomething went wrong. Check the logs.\033[0m")

## misc
session = PromptSession()
short_memory = short_mem()


## making of main
if __name__ == "__main__":
    parser = build_parser()
    args = parser.parse_args()

    logger = setup_logging(args.verbose)
    settings = build_path(logger=logger)
    logger.debug("logger was created")

    brain = Brain(short_memory, logger=logger)

    if args.config:
            print(f"Config folder: {Path(__file__).resolve().parent / 'data' / 'conf' / 'settings.json'}")
            raise SystemExit(0)
    
    if args.version:
            print("Vebiora: 0.1.2")
            raise SystemExit(0)
    
    if args.prompt:
            try:
               brain = Brain(short_memory=short_mem())
               response = brain.Ask(args.prompt)
            except (RuntimeError, TimeoutError) as exc:
                 logger.error("%s", exc)
                 raise SystemExit(1) from exc
            print(f"VebAI: {response['answer']}")
            raise SystemExit(0)
    
    else:
         main()
