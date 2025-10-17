import requests
import json
import time
import os
from dotenv import load_dotenv

load_dotenv()

# 🔧 RunPod URLs and API Key
RUNPOD_URL = os.getenv("RUNPOD_RUN_URL")
STATUS_URL = os.getenv("RUNPOD_STATUS_URL")
API_KEY = os.getenv("RUNPOD_API_KEY")

headers = {
    "Content-Type": "application/json",
    "Authorization": f"Bearer {API_KEY}"
}

# Workflow Paths
COLORIZE_PATH = "colorized.json"
FLUX_PATH = "flux.json"
REFERENCE_POSE_PATH = "reference_pose.json"
QWEN_EDIT_PATH = "qwen_edit.json"
CHARACTER_FLUX_PATH = "character_flux.json"
GOVERNMENT_PATH = "government.json"
COLORIZE_QWEN_PATH = "qwen_colorized.json"


def run_workflow(data, workflow_name):
    """Run a workflow and return S3 URLs from output."""
    print(f"\n=== Running {workflow_name} Workflow ===")
    try:
        # 🔹 Trigger job
        response = requests.post(RUNPOD_URL, headers=headers, json=data)
        response.raise_for_status()
        result = response.json()
        print("Job triggered:", result)

        job_id = result.get("id") or result.get("job_id")
        if not job_id:
            raise ValueError("Job ID not found!")

        s3_urls = []
        seen_logs = set()

        # 🔹 Poll until job completes
        while True:
            status_response = requests.get(f"{STATUS_URL}/{job_id}", headers=headers)
            status_response.raise_for_status()
            status = status_response.json()

            # Show new logs
            logs = status.get("logs", [])
            for line in logs:
                if line not in seen_logs:
                    seen_logs.add(line)
                    print(line)

            job_status = status.get("status")
            print("Current status:", job_status)

            if job_status == "COMPLETED":
                print(f"\n🎉 {workflow_name} Workflow completed!")

                # ✅ Extract URLs from outputFiles (some workers use this)
                output_files = status.get("outputFiles")
                if output_files:
                    print("✅ Found output files:", output_files)
                    s3_urls.extend(output_files)

                # ✅ Extract URLs from output.images (ComfyUI format)
                if "output" in status:
                    output = status["output"]
                    print("📦 Raw output:", output)

                    if isinstance(output, dict) and "images" in output:
                        for img in output["images"]:
                            if "data" in img and str(img["data"]).startswith("http"):
                                s3_urls.append(img["data"])
                                print("✅ Found image S3 URL:", img["data"])
                    elif isinstance(output, dict):
                        # fallback if URLs are plain strings
                        urls = [
                            v for v in output.values()
                            if isinstance(v, str) and v.startswith("http")
                        ]
                        s3_urls.extend(urls)

                if s3_urls:
                    print("\nAll S3 URLs:", s3_urls)
                else:
                    print("⚠️ No S3 URLs found in status output.")

                break

            elif job_status == "FAILED":
                print(f"❌ {workflow_name} Workflow failed:", status)
                break

            time.sleep(3)

        return s3_urls

    except Exception as e:
        print("Error:", e)
        return []


def main():
    workflow_map = {
        1: ("COLORIZE", COLORIZE_PATH),
        2: ("FLUX", FLUX_PATH),
        3: ("REFERENCE_POSE", REFERENCE_POSE_PATH),
        4: ("QWEN_EDIT", QWEN_EDIT_PATH),
        5: ("CHARACTER_FLUX", CHARACTER_FLUX_PATH),
        6: ("GOVERNMENT", GOVERNMENT_PATH),
        7: ("COLORIZE_QWEN", COLORIZE_QWEN_PATH)
    }

    while True:
        print("\nAvailable Workflows:")
        for k, v in workflow_map.items():
            print(f"{k}. {v[0]}")
        choice = input("Enter workflow number to run (or 'q' to quit): ").strip()
        if choice.lower() == 'q':
            break
        if not choice.isdigit() or int(choice) not in workflow_map:
            print("Invalid choice! Enter a number between 1-5.")
            continue

        workflow_number = int(choice)
        workflow_name, workflow_path = workflow_map[workflow_number]

        # Load workflow JSON
        with open(workflow_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        # Collect inputs based on workflow type
        if workflow_number == 1:  # COLORIZE

           # Add image url and input you want to use in workflow
            url = "https://i.postimg.cc/W1sr6H9H/test-bnw-2.jpg"
            prompt = "a realistic colorized photograph, vivid natural colors, well-balanced contrast, detailed skin tones, sharp focus"
            
            # change json dynamically
            data["input"]["workflow"]["34"]["inputs"]["url_or_path"] = url
            data["input"]["workflow"]["2"]["inputs"]["text"] = prompt

            print("✅ Updated Workflow Parameters:")
            print(f"Image URL: {url}")
            print(f"Prompt: {prompt}")

        elif workflow_number == 2:  # FLUX

            #Change these variables according to you 
            custom_lora_name = "myLora.safetensors"
            custom_lora_url  = os.getenv("LORA_URL", "https://example.com/default-lora.safetensors")
            prompt_text      = "sheyAI, photo of a man with glasses wearing a tuxedo, cinematic, ultra-realistic"
            width            = 512
            height           = 512
            upscale_by       = 2

            # change json dynamically
            data["input"]["custom_models"][0]["name"] = custom_lora_name
            data["input"]["custom_models"][0]["url"]  = custom_lora_url
            data["input"]["workflow"]["6"]["inputs"]["text"] = prompt_text
            data["input"]["workflow"]["28"]["inputs"]["lora_name"] = custom_lora_name
            data["input"]["workflow"]["29"]["inputs"]["width"]  = width
            data["input"]["workflow"]["29"]["inputs"]["height"] = height
            data["input"]["workflow"]["30"]["inputs"]["upscale_by"] = upscale_by

            print("✅ Updated Workflow Parameters:")
            print(f"Lora: {custom_lora_name}")
            print(f"Lora URL: {custom_lora_url}")
            print(f"Image Size: {width}x{height}")
            print(f"Upscale: {upscale_by}")
            print(f"Prompt: {prompt_text}")


        elif workflow_number == 3:  # REFERENCE_POSE
            # Add image url and input you want to use in workflow
            url_node41 = "https://i.postimg.cc/bwMcy6nr/Female-T-Shirt-Model-7.jpg"
            url_node40 = "https://i.postimg.cc/1XM2LMPW/Female-sleeveless-Dress-Model-6.jpg"
            prompt = "refcontrolpose change pose to photo with reference from left side, white background"
            
            # change json dynamically
            data["input"]["workflow"]["41"]["inputs"]["url_or_path"] = url_node41
            data["input"]["workflow"]["40"]["inputs"]["url_or_path"] = url_node40
            data["input"]["workflow"]["18"]["inputs"]["text"] = prompt

            print("✅ Updated Workflow Parameters:")
            print(f"Reference Image URL: {url_node41}")
            print(f"Reference Image URL: {url_node40}")
            print(f"Prompt: {prompt}")

        elif workflow_number == 4:  # QWEN_EDIT

            # Add image url and input you want to use in workflow
            url_node115 = "https://i.postimg.cc/j2fszprG/Female-Dress-Shirt-Model-1.jpg"
            url_node116 = "https://i.postimg.cc/cHsYkcJr/Female-Dress-3.jpg"
            prompt_node111 = "replace full clothes of girl in image1 with dress in image2"

            # change json dynamically
            data["input"]["workflow"]["115"]["inputs"]["url_or_path"] = url_node115
            data["input"]["workflow"]["116"]["inputs"]["url_or_path"] = url_node116
            data["input"]["workflow"]["111"]["inputs"]["text"] = prompt_node111

            print("✅ Updated Workflow Parameters:")
            print(f"Image 1 URL: {url_node115}")
            print(f"Image 2 URL: {url_node116}")
            print(f"Prompt: {prompt_node111}")

        elif workflow_number == 5:  # CHARACTER_FLUX

            # Add image url and input you want to use in workflow
            url_node509 = "https://i.postimg.cc/1XM2LMPW/Female-sleeveless-Dress-Model-6.jpg"
            prompt_node460 = "refcontrolpose change pose to photo with reference from left side, white background, (preserve the face:1.3) and facial features exact and clothes. you should not change any details in the face, preserve it as it is.freckles as it is."

            # change json dynamically
            data["input"]["workflow"]["509"]["inputs"]["url_or_path"] = url_node509
            data["input"]["workflow"]["460"]["inputs"]["text"] = prompt_node460

            print("✅ Updated Workflow Parameters:")
            print(f"Reference Image URL: {url_node509}")
            print(f"Prompt: {prompt_node460}")

        elif workflow_number == 6:  # GOVERNMENT

            # Add image url and input you want to use in workflow
            custom_lora_name = "myLora.safetensors"
            custom_lora_url = os.getenv("LORA_URL", "https://example.com/default-lora.safetensors")
            width = 512
            height = 512
            upscale_by = 2
            prompt_text = "sheyAI, frontal photo of a man, neutral expression, light-blue background"

            # Assigning variables to JSON
            data["input"]["custom_models"][0]["name"] = custom_lora_name
            data["input"]["custom_models"][0]["url"] = custom_lora_url
            data["input"]["workflow"]["28"]["inputs"]["lora_name"] = custom_lora_name
            data["input"]["workflow"]["29"]["inputs"]["width"] = width
            data["input"]["workflow"]["29"]["inputs"]["height"] = height
            data["input"]["workflow"]["30"]["inputs"]["upscale_by"] = upscale_by
            data["input"]["workflow"]["6"]["inputs"]["text"] = prompt_text
        

            # print the customized parts for clarity
            print("✅ Updated Workflow Parameters:")
            print(f"Lora: {custom_lora_name}")
            print(f"Lora URL: {custom_lora_url}")
            print(f"Image Size: {width}x{height}")
            print(f"Upscale: {upscale_by}")
            print(f"Prompt: {prompt_text}")

        elif workflow_number == 7:  # COLORIZE_QWEN

            # Add image url and input you want to use in workflow
            url_node115 = "https://i.postimg.cc/W1sr6H9H/test-bnw-2.jpg"
            prompt = "a realistic colorized photograph, vivid natural colors, well-balanced contrast, detailed skin tones, sharp focus"

            # change json dynamically
            data["input"]["workflow"]["115"]["inputs"]["url_or_path"] = url_node115
            data["input"]["workflow"]["111"]["inputs"]["text"] = prompt

            print("✅ Updated Workflow Parameters:")
            print(f"Image URL: {url_node115}")
            print(f"Prompt: {prompt}")    

        # Run workflow
        run_workflow(data, workflow_name)

    print("\nAll workflows done!")


if __name__ == "__main__":
    main()
