from app import app
from superstore_retail import report
app.add_api_route('/superstore',report,methods=['POST'])
