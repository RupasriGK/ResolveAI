
"""
ITResolve RAG Evaluation Dataset.

Relevance grades:
0 = Not relevant
1 = Slightly relevant
2 = Relevant
3 = Highly relevant
"""

NETWORK_DOCUMENT_ID = "064241be-fe86-4493-a806-87644b155727"

WIFI_NO_INTERNET = {
    "question_id": "network_001",

    "question": (
        "Windows Wi-Fi is connected but there is no internet. "
        "How can I fix it?"
    ),

    "expected_relevant_chunks": {
        f"{NETWORK_DOCUMENT_ID}_chunk_0": 1,
        f"{NETWORK_DOCUMENT_ID}_chunk_1": 1,
        f"{NETWORK_DOCUMENT_ID}_chunk_2": 3,
        f"{NETWORK_DOCUMENT_ID}_chunk_3": 3,
        f"{NETWORK_DOCUMENT_ID}_chunk_4": 2,
        f"{NETWORK_DOCUMENT_ID}_chunk_5": 0,
        f"{NETWORK_DOCUMENT_ID}_chunk_6": 1,
        f"{NETWORK_DOCUMENT_ID}_chunk_7": 1,
        f"{NETWORK_DOCUMENT_ID}_chunk_8": 2,
        f"{NETWORK_DOCUMENT_ID}_chunk_9": 0,
        f"{NETWORK_DOCUMENT_ID}_chunk_10": 0,
        f"{NETWORK_DOCUMENT_ID}_chunk_11": 1,
        f"{NETWORK_DOCUMENT_ID}_chunk_12": 1,
    },
}


WIFI_CONNECTION_FAILURE = {
    "question_id": "network_002",

    "question": (
        "My laptop cannot connect to the company Wi-Fi. "
        "How can I fix this problem?"
    ),

    "expected_relevant_chunks": {
        f"{NETWORK_DOCUMENT_ID}_chunk_0": 1,
        f"{NETWORK_DOCUMENT_ID}_chunk_1": 3,
        f"{NETWORK_DOCUMENT_ID}_chunk_2": 3,
        f"{NETWORK_DOCUMENT_ID}_chunk_3": 1,
        f"{NETWORK_DOCUMENT_ID}_chunk_4": 0,
        f"{NETWORK_DOCUMENT_ID}_chunk_5": 0,
        f"{NETWORK_DOCUMENT_ID}_chunk_6": 0,
        f"{NETWORK_DOCUMENT_ID}_chunk_7": 0,
        f"{NETWORK_DOCUMENT_ID}_chunk_8": 0,
        f"{NETWORK_DOCUMENT_ID}_chunk_9": 0,
        f"{NETWORK_DOCUMENT_ID}_chunk_10": 0,
        f"{NETWORK_DOCUMENT_ID}_chunk_11": 2,
        f"{NETWORK_DOCUMENT_ID}_chunk_12": 1,
    },
}


SLOW_INTERNET = {
    "question_id": "network_003",

    "question": (
        "My internet connection is extremely slow. "
        "Websites and applications are taking too long to load."
    ),

    "expected_relevant_chunks": {
        f"{NETWORK_DOCUMENT_ID}_chunk_0": 1,
        f"{NETWORK_DOCUMENT_ID}_chunk_1": 0,
        f"{NETWORK_DOCUMENT_ID}_chunk_2": 0,
        f"{NETWORK_DOCUMENT_ID}_chunk_3": 1,
        f"{NETWORK_DOCUMENT_ID}_chunk_4": 3,
        f"{NETWORK_DOCUMENT_ID}_chunk_5": 3,
        f"{NETWORK_DOCUMENT_ID}_chunk_6": 0,
        f"{NETWORK_DOCUMENT_ID}_chunk_7": 0,
        f"{NETWORK_DOCUMENT_ID}_chunk_8": 1,
        f"{NETWORK_DOCUMENT_ID}_chunk_9": 0,
        f"{NETWORK_DOCUMENT_ID}_chunk_10": 0,
        f"{NETWORK_DOCUMENT_ID}_chunk_11": 1,
        f"{NETWORK_DOCUMENT_ID}_chunk_12": 1,
        f"{NETWORK_DOCUMENT_ID}_chunk_13": 1,
    },
}

VPN_CONNECTION_FAILURE = {
    "question_id": "network_004",

    "question": (
        "I cannot connect to the company VPN. "
        "The VPN connection keeps failing."
    ),

    "expected_relevant_chunks": {
        f"{NETWORK_DOCUMENT_ID}_chunk_0": 0,
        f"{NETWORK_DOCUMENT_ID}_chunk_1": 0,
        f"{NETWORK_DOCUMENT_ID}_chunk_2": 0,
        f"{NETWORK_DOCUMENT_ID}_chunk_3": 1,
        f"{NETWORK_DOCUMENT_ID}_chunk_4": 0,
        f"{NETWORK_DOCUMENT_ID}_chunk_5": 3,
        f"{NETWORK_DOCUMENT_ID}_chunk_6": 3,
        f"{NETWORK_DOCUMENT_ID}_chunk_7": 3,
        f"{NETWORK_DOCUMENT_ID}_chunk_8": 1,
        f"{NETWORK_DOCUMENT_ID}_chunk_9": 0,
        f"{NETWORK_DOCUMENT_ID}_chunk_10": 0,
        f"{NETWORK_DOCUMENT_ID}_chunk_11": 0,
        f"{NETWORK_DOCUMENT_ID}_chunk_12": 0,
        f"{NETWORK_DOCUMENT_ID}_chunk_13": 0,
    },
}
DNS_RESOLUTION_ERROR = {
    "question_id": "network_005",
    "question": "I am getting a DNS resolution error when opening a website.",
    "expected_relevant_chunks": {
        f"{NETWORK_DOCUMENT_ID}_chunk_0": 1,
        f"{NETWORK_DOCUMENT_ID}_chunk_1": 0,
        f"{NETWORK_DOCUMENT_ID}_chunk_2": 0,
        f"{NETWORK_DOCUMENT_ID}_chunk_3": 1,
        f"{NETWORK_DOCUMENT_ID}_chunk_4": 0,
        f"{NETWORK_DOCUMENT_ID}_chunk_5": 0,
        f"{NETWORK_DOCUMENT_ID}_chunk_6": 0,
        f"{NETWORK_DOCUMENT_ID}_chunk_7": 3,
        f"{NETWORK_DOCUMENT_ID}_chunk_8": 3,
        f"{NETWORK_DOCUMENT_ID}_chunk_9": 0,
        f"{NETWORK_DOCUMENT_ID}_chunk_10": 0,
        f"{NETWORK_DOCUMENT_ID}_chunk_11": 0,
        f"{NETWORK_DOCUMENT_ID}_chunk_12": 0,
        f"{NETWORK_DOCUMENT_ID}_chunk_13": 0,
    },
}

EVALUATION_DATASET = [
    WIFI_NO_INTERNET,
    WIFI_CONNECTION_FAILURE,
    SLOW_INTERNET,
    VPN_CONNECTION_FAILURE,
    DNS_RESOLUTION_ERROR,
]