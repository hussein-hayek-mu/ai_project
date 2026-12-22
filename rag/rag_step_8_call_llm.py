from openai import OpenAI

# RESTO24: base_url, model and temperature come from the .env file and the AI Settings page
# (the .env file uses OpenRouter). extra_body turns off the hidden "reasoning" of the
# OpenRouter model: with it, the model used all the max_tokens to think and answered nothing.
# The defaults are the course values.
def generate_answer(prompt, api_key, temperature=0.7,
                    base_url="https://api.deepseek.com", model="deepseek-chat",
                    max_tokens=500, extra_body=None):
    """
    Generate answer using DeepSeek API.
    Args:
        query: User's question
        retrieved_chunks: List of relevant document chunks
        api_key: DeepSeek API key  
    Returns: Generated answer from LLM
    """
    print("\n" + "=" * 25)
    print("STEP 8: Generate answer with LLM")
    print("=" * 25)
    
    # Initialize OpenAI client with DeepSeek endpoint
    client = OpenAI(
        api_key=api_key,
        base_url=base_url,
        timeout=30,     # the default is 10 minutes: the customer would wait forever
        max_retries=2,  # try a stuck request again, but not too often (each try can cost tokens)
    )
    
    print("\nSending request to DeepSeek...")
    print(f"  - Prompt length: {len(prompt)} characters")
    
    # Call DeepSeek API
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "user", "content": prompt}
            ],
            temperature=temperature,
            max_tokens=max_tokens,
            extra_body=extra_body
        )
        
        answer = response.choices[0].message.content
        
        print("Answer generated successfully")
        print(f"  - Response length: {len(answer)} characters")
        print("Answer: \n", answer)
        return answer
        
    except Exception as e:
        error_msg = f"Error calling DeepSeek API: {e}"
        print(f"✗ {error_msg}")
        return error_msg
