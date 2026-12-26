
import os
import certifi

from dotenv import load_dotenv
from neo4j import GraphDatabase

# Load environment variables
load_dotenv()

# Configure SSL certificates
os.environ["SSL_CERT_FILE"] = certifi.where()

# Neo4j configuration
NEO4J_URI = os.getenv("NEO4J_URI")
NEO4J_USERNAME = os.getenv("NEO4J_USERNAME")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")
NEO4J_DATABASE = os.getenv("NEO4J_DATABASE")
PROJECT_ID = os.getenv("PROJECT_ID", "TN_AGRICULTURE_KG")


class Neo4jConnection:

    def __init__(self):

        if not all([
            NEO4J_URI,
            NEO4J_USERNAME,
            NEO4J_PASSWORD,
            NEO4J_DATABASE
        ]):
            raise ValueError(
                "Missing Neo4j configuration. Check your .env file."
            )

        self.driver = GraphDatabase.driver(
            NEO4J_URI,
            auth=(NEO4J_USERNAME, NEO4J_PASSWORD)
        )

    def verify_connection(self):

        self.driver.verify_connectivity()

        print("Neo4j Aura connection successful!")

    def execute_query(self, query, parameters=None):

        with self.driver.session(
            database=NEO4J_DATABASE
        ) as session:

            result = session.run(
                query,
                parameters or {}
            )

            return [record.data() for record in result]

    def close(self):

        self.driver.close()


if __name__ == "__main__":

    db = Neo4jConnection()

    try:

        db.verify_connection()

        query = """
        MATCH (s:TNA_Scheme {
            project_id: $project_id
        })
        RETURN s.scheme_id AS scheme_id,
               s.name AS scheme_name
        """

        results = db.execute_query(
            query,
            {"project_id": PROJECT_ID}
        )

        print("\nAgriculture Knowledge Graph:")
        print(results)

    except Exception as e:

        print("Neo4j connection error:", str(e))

    finally:

        db.close()
