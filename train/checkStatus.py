"""Inspect an existing job. Requires the optional openai package and OPENAI_API_KEY."""
import argparse

if __name__ == "__main__":
    from openai import OpenAI

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job_id")
    job = OpenAI().fine_tuning.jobs.retrieve(parser.parse_args().job_id)
    print(job.id, job.status, job.fine_tuned_model)
    if job.error:
        print(job.error.message)
