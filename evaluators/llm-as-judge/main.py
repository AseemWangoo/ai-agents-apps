from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel, Field

load_dotenv()


client = OpenAI()


class Similarity_Score(BaseModel):
    similarity_score: int = Field(
        description="Semantic similarity score between 1 and 10, where 1 means unrelated and 10 means identical."
    )


# Our evaluator
def compare_semantic_similarity(inputs: dict, reference_outputs: dict, outputs: dict):
    input_question = inputs["question"]
    reference_response = reference_outputs["output"]
    run_response = outputs["output"]

    completion = client.beta.chat.completions.parse(
        model="gpt-4o",
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a semantic similarity evaluator. Compare the meanings of two responses to a question, "
                    "Reference Response and New Response, where the reference is the correct answer, and we are trying to judge if the new response is similar. "
                    "Provide a score between 1 and 10, where 1 means completely unrelated, and 10 means identical in meaning."
                ),
            },
            {
                "role": "user",
                "content": f"Question: {input_question}\n Reference Response: {reference_response}\n Run Response: {run_response}",
            },
        ],
        response_format=Similarity_Score,
    )

    # print(completion)
    similarity_score = completion.choices[0].message.parsed

    return {
        "score": similarity_score.similarity_score,
        "key": "similarity",
    }


# Testing evaluator
inputs = {"question": "Is LangSmith natively integrated with LangChain?"}
reference_outputs = {
    "output": "Yes, LangSmith is natively integrated with LangChain, as well as LangGraph."
}

outputs = {"output": "No, LangSmith is NOT integrated with LangChain."}

similarity_score = compare_semantic_similarity(
    inputs=inputs,
    reference_outputs=reference_outputs,
    outputs=outputs,
)

print(f"Semantic Similarity score: {similarity_score}")
