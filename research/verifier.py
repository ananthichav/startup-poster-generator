def create_evidence_record(
    value,
    source_url,
    evidence_text
):
    return {
        "value": value,
        "source": source_url,
        "evidence": evidence_text[:500]
    }


def find_evidence_for_value(
    field,
    value,
    research_results
):

    if not value:
        return None

    if field == "description":

        for result in research_results:

            if (
                "company overview" in result["query"].lower()
                or
                "about" in result["title"].lower()
            ):

                return create_evidence_record(
                    value=value,
                    source_url=result["url"],
                    evidence_text=result["content"]
                )

    for result in research_results:

        content = result["content"]

        if str(value).lower() in content.lower():

            return create_evidence_record(
                value=value,
                source_url=result["url"],
                evidence_text=content
            )

    return None


def verify_company_data(
    company,
    research_results
):

    verified = {
        "company_name": company["company_name"],
        "verified_facts": {},
        "sources": company["sources"]
    }

    fields_to_verify = [
        "founded",
        "headquarters",
        "employees",
        "description"
    ]

    for field in fields_to_verify:

        evidence = find_evidence_for_value(
            field,
            company.get(field),
            research_results
        )

        if evidence:

            verified["verified_facts"][field] = evidence

    return verified