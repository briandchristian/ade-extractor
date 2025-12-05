"""LandingAI ADE Document Extractor Actor.

This Actor wraps the LandingAI Agentic Document Extraction (ADE) library to extract
structured data from visual documents (PDFs and images) via API.

The Actor performs the following operations:
1. Accepts input parameters: apiKey, documentUrl/documentPath, instructions, saveGroundings
2. Initializes the ADEClient with the provided API key
3. Extracts structured data from the document using the ADE API
4. Saves grounding images to key-value store (if requested)
5. Pushes extraction results to the dataset

For more information about LandingAI ADE:
https://landing.ai/

For Apify SDK documentation:
https://docs.apify.com/sdk/python
"""

from __future__ import annotations

import os
import time
from typing import Any

from apify import Actor
import httpx

# LandingAI ADE client for document extraction
try:
    from landingai_ade import AsyncLandingAIADE
    from landingai_ade import APIConnectionError
except ImportError:
    # Graceful handling if library is not installed (for testing)
    AsyncLandingAIADE = None
    APIConnectionError = Exception


async def extract_document(
    api_key: str,
    document_source: str | None,
    instructions: str,
    is_url: bool = True,
    proxy_url: str | None = None,
) -> dict[str, Any]:
    """Extract structured data from a document using LandingAI ADE.

    Args:
        api_key: LandingAI API key for authentication
        document_source: URL or local path to the document
        instructions: Instructions for what to extract (logged for reference)
        is_url: Whether document_source is a URL (True) or local path (False)
        proxy_url: Optional proxy URL to route API calls through

    Returns:
        Dictionary containing:
            - chunks: Structured document chunks
            - markdown: Document content as markdown
            - grounding: Visual grounding information
            - metadata: Job metadata (credits, duration, etc.)
            - extraction_time_seconds: Time taken for extraction

    Raises:
        ValueError: If document_source is invalid
        APIConnectionError: If API authentication or connection fails
    """
    if not document_source:
        raise ValueError('Document source (URL or path) must be provided')

    Actor.log.info(f'Initializing ADE client for document: {document_source}')
    if proxy_url:
        Actor.log.info(f'Using proxy: {proxy_url}')
    
    start_time = time.time()

    # Configure httpx client with proxy if provided
    http_client = None
    if proxy_url:
        # Create httpx async client with proxy configuration
        http_client = httpx.AsyncClient(
            proxies=proxy_url,
            timeout=httpx.Timeout(300.0, connect=60.0),
        )
    
    # Initialize the ADE client with API key and optional custom http client
    if http_client:
        client = AsyncLandingAIADE(apikey=api_key, http_client=http_client)
    else:
        client = AsyncLandingAIADE(apikey=api_key)

    try:
        # Parse the document based on source type
        if is_url:
            Actor.log.info(f'Parsing document from URL: {document_source}')
            result = await client.parse(document_url=document_source)
        else:
            Actor.log.info(f'Parsing document from file: {document_source}')
            with open(document_source, 'rb') as f:
                document_bytes = f.read()
            result = await client.parse(document=document_bytes)

        extraction_time = time.time() - start_time

        # Extract relevant data from result
        output = {
            'chunks': [chunk.model_dump() for chunk in result.chunks] if result.chunks else [],
            'markdown': result.markdown or '',
            'grounding': result.grounding or {},
            'metadata': result.metadata.model_dump() if result.metadata else {},
            'extraction_time_seconds': extraction_time,
        }

        Actor.log.info(f'Successfully parsed document in {extraction_time:.2f} seconds')
        Actor.log.info(f'Credit usage: {result.metadata.credit_usage if result.metadata else "unknown"}')
        Actor.log.info(f'Page count: {result.metadata.page_count if result.metadata else "unknown"}')
        return output

    except APIConnectionError as e:
        Actor.log.error(f'API connection error: {str(e)}')
        raise
    except Exception as e:
        Actor.log.error(f'Unexpected error during extraction: {str(e)}')
        raise
    finally:
        # Close the http client if we created one
        if http_client:
            await http_client.aclose()


async def save_grounding_data(grounding_dict: dict[str, Any]) -> int:
    """Save grounding metadata to the key-value store.

    Grounding data contains information about where text was extracted from in the document.

    Args:
        grounding_dict: Dictionary mapping chunk IDs to grounding objects

    Returns:
        Number of grounding entries saved
    """
    if not grounding_dict:
        Actor.log.info('No grounding data to save')
        return 0

    Actor.log.info(f'Saving {len(grounding_dict)} grounding entries to key-value store')
    
    saved_count = 0
    for chunk_id, grounding in grounding_dict.items():
        try:
            # Save grounding metadata as JSON
            key = f'grounding-{chunk_id}'
            grounding_data = grounding.model_dump() if hasattr(grounding, 'model_dump') else grounding
            await Actor.set_value(key, grounding_data, content_type='application/json')
            saved_count += 1
            Actor.log.debug(f'Saved grounding data: {key}')
        except Exception as e:
            Actor.log.warning(f'Failed to save grounding {chunk_id}: {str(e)}')
    
    Actor.log.info(f'Successfully saved {saved_count} grounding entries')
    return saved_count


async def main() -> None:
    """Main entry point for the LandingAI ADE Extractor Actor.

    This coroutine handles:
    1. Input validation and retrieval
    2. Document extraction using ADE
    3. Storage of results and grounding images
    4. Error handling and logging

    The Actor uses async/await for optimal I/O performance with the Apify platform
    and external API calls.
    """
    async with Actor:
        Actor.log.info('Starting LandingAI ADE Document Extractor')

        # Retrieve and validate input
        actor_input = await Actor.get_input()
        if not actor_input:
            raise ValueError('No input provided. Please provide required parameters.')

        # Extract input parameters
        api_key = actor_input.get('apiKey')
        document_url = actor_input.get('documentUrl')
        document_path = actor_input.get('documentPath')
        instructions = actor_input.get('instructions', 'Extract all key information from this document.')
        save_groundings = actor_input.get('saveGroundings', False)
        use_proxies = actor_input.get('useProxies', False)
        proxy_configuration = actor_input.get('proxyConfiguration', {})

        # Validate required parameters
        if not api_key:
            raise ValueError('Missing required parameter: apiKey')

        if not document_url and not document_path:
            raise ValueError('Either documentUrl or documentPath must be provided')

        # Validate URL format
        if document_url:
            if document_url.startswith('chrome-extension://'):
                # Extract the real URL from Chrome's PDF viewer wrapper
                real_url = document_url.split('chrome-extension://')[1]
                if '/https://' in real_url:
                    real_url = 'https://' + real_url.split('/https://')[-1]
                elif '/http://' in real_url:
                    real_url = 'http://' + real_url.split('/http://')[-1]
                else:
                    raise ValueError(
                        'Invalid documentUrl: Chrome extension URL detected. '
                        'Please use the actual document URL (e.g., https://example.com/doc.pdf) '
                        'instead of the Chrome PDF viewer URL.'
                    )
                Actor.log.warning(f'Chrome extension URL detected. Using extracted URL: {real_url}')
                document_url = real_url
            elif not (document_url.startswith('http://') or document_url.startswith('https://')):
                raise ValueError(
                    f'Invalid documentUrl: "{document_url}". '
                    'URL must start with http:// or https://'
                )

        if document_url and document_path:
            Actor.log.warning('Both documentUrl and documentPath provided. Using documentUrl.')

        # Determine document source and type
        document_source = document_url or document_path
        is_url = bool(document_url)

        Actor.log.info(f'Processing document: {document_source}')
        Actor.log.info(f'Instructions: {instructions}')
        
        # Configure proxy if enabled
        proxy_url = None
        if use_proxies:
            Actor.log.info('Proxy support enabled - configuring Apify proxy')
            try:
                # Get Apify proxy URL using the proxy configuration
                proxy_info = await Actor.create_proxy_configuration(proxy_configuration)
                if proxy_info:
                    proxy_url = await proxy_info.new_url()
                    Actor.log.info(f'Proxy configured successfully')
                else:
                    Actor.log.warning('Failed to configure proxy - continuing without proxy')
            except Exception as e:
                Actor.log.warning(f'Proxy configuration error: {str(e)} - continuing without proxy')

        # Track total execution time
        total_start_time = time.time()

        try:
            # Extract document data
            extraction_result = await extract_document(
                api_key=api_key,
                document_source=document_source,
                instructions=instructions,
                is_url=is_url,
                proxy_url=proxy_url,
            )

            # Save grounding data if requested
            groundings_count = 0
            if save_groundings:
                groundings_count = await save_grounding_data(extraction_result.get('grounding', {}))

            # Calculate total time
            total_time = time.time() - total_start_time

            # Prepare output data for dataset
            output_data = {
                'chunks': extraction_result['chunks'],
                'markdown': extraction_result['markdown'],
                'metadata': extraction_result['metadata'],
                'document_source': document_source,
                'extraction_time_seconds': extraction_result['extraction_time_seconds'],
                'total_time_seconds': total_time,
                'instructions': instructions,
                'groundings_saved': save_groundings,
                'groundings_count': groundings_count,
                'proxy_used': bool(proxy_url),
            }

            # Push results to dataset
            await Actor.push_data(output_data)

            Actor.log.info(f'Successfully completed extraction in {total_time:.2f} seconds')
            Actor.log.info('Results have been saved to the dataset')

        except APIConnectionError as e:
            Actor.log.error(f'API Connection Error: {str(e)}')
            Actor.log.error('Please check your API key and network connection')
            raise

        except ValueError as e:
            Actor.log.error(f'Validation Error: {str(e)}')
            raise

        except Exception as e:
            Actor.log.error(f'Unexpected error: {str(e)}')
            raise
