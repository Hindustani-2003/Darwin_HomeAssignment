from mcp.server.fastmcp import FastMCP
from app import tool_core as c
mcp=FastMCP("case_db")
@mcp.tool()
def applicant_get(applicant_id: str):
    """Get applicant master record."""
    return c.applicant_get(applicant_id)
@mcp.tool()
def case_get(case_id: str):
    """Get loan case record."""
    return c.case_get(case_id)
@mcp.tool()
def case_history(applicant_id: str):
    """Get applicant case history."""
    return c.case_history(applicant_id)
if __name__=="__main__": mcp.run(transport="stdio")
