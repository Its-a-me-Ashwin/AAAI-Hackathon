"""Upload an explicitly selected training file and start a billable fine-tune."""
import argparse
from pathlib import Path

if __name__ == "__main__":
    from openai import OpenAI

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--model", required=True)
    args = parser.parse_args()
    client = OpenAI()
    with args.file.open("rb") as stream:
        upload = client.files.create(file=stream, purpose="fine-tune")
    job = client.fine_tuning.jobs.create(training_file=upload.id, model=args.model)
    print(job.id, job.status)
