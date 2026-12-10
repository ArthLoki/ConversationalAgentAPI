import os
import re
import json
import subprocess
from src.configs import gguf_models, modelfile_path
from src.ollamaModel import create_ollama_model, checkModelfile
from src.abort_process import aborting_process


def runNewModel(model_image: str, content: str):
    try:
        messages = [{"role": "user", "content": content}]
        payload = json.dumps({"model": model_image, "messages": messages})
        subprocess.Popen(["curl", "http://localhost:11434/api/chat", "-d", payload])
    except Exception as err:
        print(f"\nAn error ocurred while running new model: {err}")
        exit(1)


def parse_existing_modelfile(modelfile_name: str):
    target_path = os.path.join(modelfile_path, modelfile_name)
    with open(target_path, "r", encoding="utf-8") as file:
        content = file.read()

    # Captura o caminho/nome após a diretiva FROM
    from_match = re.search(
        r'^\s*FROM\s+["\']?([^"\n\r]+)["\']?', content, re.MULTILINE | re.IGNORECASE
    )
    modelname = ""
    if from_match:
        # Pega apenas o nome do arquivo se for um caminho absoluto/relativo
        modelname = os.path.basename(from_match.group(1).strip())

    # Captura o bloco SYSTEM (com aspas triplas, normais ou inline)
    system_match = re.search(
        r'^\s*SYSTEM\s+(?:"""(.*?)"""|\'\'\'(.*?)\'\'\'|"(.*?)"|\'(.*?)\'|(.*))',
        content,
        re.MULTILINE | re.DOTALL | re.IGNORECASE,
    )
    systemContent = ""
    if system_match:
        systemContent = next(g for g in system_match.groups() if g is not None).strip()

    return modelname, systemContent


def main():
    print("\n>>> Step 1: Create a Modelfile by answering a few questions")
    modelfile_name = input("\nChoose a name for the modelfile: ")

    modelfileAlreadyExists = checkModelfile(modelfile_name)
    if not modelfileAlreadyExists:
        print(
            "\n-----------------\nOLLAMA MODELS VALID MODELS:\n{}\n-----------------\n".format(
                "\n".join(gguf_models)
            )
        )
        modelname = input("\nEnter a valid model name: ")

        with open("utils/system_contents.json", "r", encoding="utf-8") as f:
            jsonSystemContent = json.load(f)

        all_characters_name = list(jsonSystemContent.keys())
        print(all_characters_name)
        print(f"\n=====================\n")
        for i, name in enumerate(all_characters_name):
            print(f"Character {i+1 if len(str(i)) <= 9 else f'0{i+1}'}: {name}")
        print(f"\n=====================\n")
        character_index = int(
            input(
                "\nChoose a character to create a modelfile for (only the numeric value): "
            )
        )

        chosenCharacter = all_characters_name[character_index - 1]
        systemContent = jsonSystemContent.get(chosenCharacter)

    else:
        print(
            f"[1] Modelfile {modelfile_name} already exists. Using existing modelfile to create ollama custom model"
        )

        # Extrai modelname e systemContent direto do Modelfile existente
        modelname, systemContent = parse_existing_modelfile(modelfile_name)

    print("\n\n>>> Step 2: Create an Ollama model")
    model_image = input("\nChoose a name for your ollama model: ")
    resOllamaModel = create_ollama_model(
        model_image.lower(), modelname, modelfile_name, systemContent
    )
    if not resOllamaModel:
        print("\nAn error occured. Try again later.")
        exit(1)

    # print("\n\n>>> Step 3: Test the new model")
    # message_content = input("\nEnter a message content: ")
    # runNewModel(model_image, message_content)
    return


if __name__ == "__main__":
    main()
