import cdsapi

REQUEST_ID = "6dc80a71-df92-4b25-abfe-6ae34d4fbe07"

client = cdsapi.Client()
remote = client.client.get_remote(REQUEST_ID)

print("Request ID:", remote.request_id)
print("Status:", remote.status)
print("Results ready:", remote.results_ready)

results = remote.get_results()

print("Server file size (bytes):", results.content_length)
print("Content type:", results.content_type)