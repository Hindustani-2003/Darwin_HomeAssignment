from mcp.server.fastmcp import FastMCP
from app import tool_core as c
mcp=FastMCP("doc_store")
@mcp.tool()
def case_docs(case_id: str):
    """List document IDs attached to a case."""
    return c.case_docs(case_id)
@mcp.tool()
def doc_get_text(doc_id: str):
    """Read a document's UTF-8 text."""
    return c.doc_get_text(doc_id)
@mcp.tool()
def product_get(product_code: str):
    """Get product and its required documents."""
    return c.product_get(product_code)
if __name__=="__main__": mcp.run(transport="stdio")
