from mcp.server.fastmcp import FastMCP
from app import tool_core as c
mcp=FastMCP("kyc_rules")
@mcp.tool()
def validate_id_format(value: str):
    """Validate PAN/Aadhaar format without returning identity data."""
    return c.validate_id_format(value)
@mcp.tool()
def name_match_score(a: str,b: str):
    """Return normalized name similarity score."""
    return c.name_match_score(a,b)
@mcp.tool()
def required_docs(product_code: str):
    """Return documents mandatory for a product."""
    return c.required_docs(product_code)
if __name__=="__main__": mcp.run(transport="stdio")
