
import os
import certifi
from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv()

os.environ["SSL_CERT_FILE"] = certifi.where()

URI = os.getenv("NEO4J_URI").replace(
    "neo4j+s://", "bolt+s://"
)

USERNAME = os.getenv("NEO4J_USERNAME")
PASSWORD = os.getenv("NEO4J_PASSWORD")
DATABASE = os.getenv("NEO4J_DATABASE")

driver = GraphDatabase.driver(
    URI,
    auth=(USERNAME, PASSWORD)
)

try:
    driver.verify_connectivity()
    print("1. CONNECTION SUCCESSFUL!")

    with driver.session(database=DATABASE) as session:
        result = session.run("RETURN 1 AS test")
        record = result.single()

        print("2. DATABASE QUERY SUCCESSFUL!")
        print("Database:", DATABASE)
        print("Test result:", record["test"])

except Exception as e:
    print("ERROR TYPE:", type(e).__name__)
    print("ERROR DETAILS:", str(e))
    print("ERROR CODE:", getattr(e, "code", None))

finally:
    driver.close()
