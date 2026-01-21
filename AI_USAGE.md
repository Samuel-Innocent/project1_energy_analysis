# AI Usage Documentation

This document outlines how AI was used during the development of the **Energy Consumption & Weather Analysis Dashboard** project.  
It covers the tools used, the most effective prompts, mistakes discovered and corrected, time saved through AI assistance, and key lessons learned.  
The purpose is to demonstrate practical, real-world problem-solving skills, especially in debugging and improving AI-generated code.

## AI Tools Used
- **ChatGPT** (OpenAI)
- **Gemini**

One specific challenge AI helped me solve was the dashboard styling. My app was breaking in 'Dark Mode,' making text invisible. I worked with Gemini to write adaptive CSS that automatically adjusts the text color based on the user's theme, ensuring the dashboard looks professional in any environment.

## Most Effective Prompts
- *"Enhance the Streamlit dashboard to meet the visualization requirements: interactive map, dropdown menu, dual-axis time series, correlation plot with regression, and usage patterns heatmap"*
- *"Rewrite the pipeline so it works with my `combined_data.csv` structure"*

These prompts provided targeted, structured instructions that allowed the AI to return production-ready code with minimal edits.

## AI Mistakes Found and Fixed
- **Issue:** The AI-generated pipeline code did not treat the NOAA API key as a string literal.  
  The generated code had:
  ```python
  NOAA_API_KEY = NJYpZuQzQUDPyAlOOfUmTnNlbWxkeMBz

This caused a pipeline crash because the Python interpreter treated the key as a variable rather than a string.

How I Discovered the Issue
While running pipeline.py, the script threw a NameError indicating that the variable NJYpZuQzQUDPyAlOOfUmTnNlbWxkeMBz was not defined.
This immediately pointed to an unquoted value in the configuration, which is a common Python error when working with API keys.

The Fix
Wrapped the NOAA API key in quotes so it would be recognized as a string:
NOAA_API_KEY = "NJYpZuQzQUDPyAlOOfUmTnNlbWxkeMBz"

What I Learned
Always check environment variable handling when using AI-generated code.

Never assume the AI will handle sensitive keys or configuration values correctly.

Testing early in the pipeline can catch configuration errors before they cascade into later stages.

Time Saved Estimate
Using ChatGPT saved an estimated 8–10 hours of manual coding and debugging.

Tasks accelerated by AI:

Writing the data processing pipeline

Structuring and cleaning CSV imports

Designing an interactive multi-visualization dashboard in Streamlit

Debugging issues quickly through iterative AI-assisted fixes

Without AI, these tasks would have required:

Reading multiple pages of documentation for Streamlit, pandas, and Plotly

Trial-and-error coding

Manual debugging of CSV handling and visualization logic

These steps would have taken significantly longer without AI assistance.
