from sentence_transformers import SentenceTransformer


MODEL_NAME = "all-MiniLM-L6-v2"


def load_embedding_model():

    model = SentenceTransformer(MODEL_NAME)

    return model


def create_embeddings(texts):

    model = load_embedding_model()

    embeddings = model.encode(
        texts,
        show_progress_bar=True
    )

    return embeddings


if __name__ == "__main__":

    texts = [
        "Machine learning is a branch of artificial intelligence.",
        "Deep learning uses neural networks.",
        "Python is commonly used for machine learning."
    ]

    embeddings = create_embeddings(texts)

    print("Embedding shape:")
    print(embeddings.shape)