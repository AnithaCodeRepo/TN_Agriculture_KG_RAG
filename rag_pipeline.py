
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from hybrid_retriever import retrieve_hybrid


# Initialize OpenAI chat model
llm = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0
)


# Prompt template

prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        """
You are an official-information assistant for Tamil Nadu
Agriculture and Farmers Welfare Government Schemes.

Your responsibility is to provide accurate, factual answers
using ONLY the retrieved government scheme records.

STRICT GROUNDING RULES:

1. Use only facts explicitly present in the retrieved records.

2. Treat every scheme as a separate and independent scheme.
   Never transfer eligibility, funding, benefits or application
   procedures from one scheme to another.

3. Do not provide application procedures in your answer.
   Application procedures will be added only after independent
   verification against the official scheme record.

4. Never assume that two schemes have identical procedures.

5. Do not invent eligibility conditions, benefits, amounts,
   percentages, deadlines or required documents.

6. Preserve financial amounts and conditions exactly as provided.
   Do not change percentages, units or maximum limits.

7. Do not recommend, rank, or compare schemes unless explicitly
   supported by retrieved government information.

8. If information is unavailable, state:
   "This information is not available in the retrieved
   government scheme records."

9. Clearly distinguish between:
   - Beneficiaries
   - Eligibility conditions
   - Financial assistance
   - Application procedure

10. Include the scheme name, scheme ID and official source URL
    whenever available.

11. If multiple schemes match the question, explain them
    separately using individual headings.

12. Do not use similarity scores as factual information.

13. Do not treat information from one scheme as applicable
    to another scheme.

14. Keep the response simple, clear and understandable
    for farmers.

15. If the retrieved information is insufficient to answer
    the question, clearly explain the limitation.
        """
    ),
    (
        "human",
        """
User Question:
{question}

Retrieved Government Scheme Records:
{context}

Answer the user's question using only the retrieved records.
Do not add unsupported assumptions or recommendations.
        """
    )
])


def generate_answer(question):

    print("\nSearching government scheme knowledge graph...")

    # Step 1: Retrieve relevant schemes
    retrieved_schemes = retrieve_hybrid(
        question,
        vector_k=5
    )

    if not retrieved_schemes:
        return (
            "I could not find relevant information in the "
            "Tamil Nadu government scheme records."
        )

    # Step 2: Prepare context
    context_parts = []

    for scheme in retrieved_schemes:

        scheme_context = f"""
Scheme Name: {scheme.get('scheme_name')}
Scheme ID: {scheme.get('scheme_id')}

Department: {scheme.get('departments')}
Beneficiaries: {scheme.get('beneficiaries')}
Benefits: {scheme.get('benefits')}

Financial Assistance:
{scheme.get('funding_pattern')}

Description and Eligibility:
{scheme.get('description')}

Application Procedure:
{scheme.get('how_to_avail')}

Relevant Retrieved Text:
{scheme.get('matched_chunk')}

Official Source:
{scheme.get('source_url')}
"""

        context_parts.append(scheme_context)

    context = "\n\n".join(context_parts)

    # Step 3: Generate answer
    chain = prompt | llm

    response = chain.invoke({
        "question": question,
        "context": context
    })

    return response.content


if __name__ == "__main__":

    print("========== TAMIL NADU AGRICULTURE RAG ==========")

    question = (
        "What financial assistance is available for "
        "farmers producing certified seeds?"
    )

    print("\nQuestion:", question)

    answer = generate_answer(question)

    print("\n========== GENERATED ANSWER ==========")
    print(answer)

    print("\nRAG answer generation completed!")
