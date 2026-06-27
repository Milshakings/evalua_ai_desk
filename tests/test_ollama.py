#!/usr/bin/env python3
"""
Test script for Ollama integration in Project IDX
"""

import sys
import time
import os

# Adjust the path to import from the 'src' directory
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.ai.ollama_manager import OllamaManager, create_chat_message

def test_connection():
    """Test 1: Verify Ollama is running"""
    print("🔍 Testing Ollama connection...")
    manager = OllamaManager()
    
    if manager.is_available():
        print("✅ Ollama is running and accessible")
        return True
    else:
        print("❌ Ollama not available")
        return False

def test_model_listing():
    """Test 2: List available models"""
    print("\n📋 Listing available models...")
    manager = OllamaManager()
    
    models = manager.list_models()
    if models:
        print(f"✅ Found {len(models)} models:")
        for model in models:
            print(f"   - {model.name} ({model.size_gb:.2f} GB)")
        return True
    else:
        print("⚠️  No models found")
        return False

def test_model_download():
    """Test 3: Download required models"""
    print("\n⬇️  Ensuring required models are ready...")
    manager = OllamaManager()
    
    def progress_callback(status, percent):
        # Use a carriage return to show progress on a single line
        print(f"   {status}: {percent:.1f}%", end='\r')
    
    success = manager.ensure_models_ready(progress_callback)
    # Print a newline to move past the progress bar
    print()

    if success:
        print("✅ All required models ready")
        return True
    else:
        print("❌ Failed to download models")
        return False

def test_simple_generation():
    """Test 4: Simple text generation"""
    print("\n✨ Testing simple generation...")
    manager = OllamaManager()
    
    prompt = "Write a one-sentence description of what a PACI educational report is."
    
    start = time.time()
    response = manager.generate('mistral:7b', prompt, max_tokens=100)
    elapsed = time.time() - start
    
    if response:
        print(f"✅ Generation successful ({elapsed:.2f}s)")
        # Strip leading/trailing whitespace for cleaner output
        print(f"Response: {response.strip()[:150]}...")
        return True
    else:
        print("❌ Generation failed")
        return False

def test_chat_completion():
    """Test 5: Chat completion"""
    print("\n💬 Testing chat completion...")
    manager = OllamaManager()
    
    messages = [
        create_chat_message('system', 'You are an educational assessment expert.'),
        create_chat_message('user', 'List 3 key components of a PACI report.')
    ]
    
    start = time.time()
    response = manager.chat('mistral:7b', messages, temperature=0.7)
    elapsed = time.time() - start
    
    if response:
        print(f"✅ Chat completion successful ({elapsed:.2f}s)")
        print(f"Response: {response.strip()[:200]}...")
        return True
    else:
        print("❌ Chat completion failed")
        return False

def test_streaming():
    """Test 6: Streaming responses"""
    print("\n📡 Testing streaming generation...")
    manager = OllamaManager()
    
    messages = [
        create_chat_message('user', 'Count from 1 to 5, one number per line.')
    ]
    
    print("Streaming output: ", end='')
    chunk_count = 0
    
    try:
        for chunk in manager.chat_stream('phi3:mini', messages, max_tokens=50):
            print(chunk, end='', flush=True)
            chunk_count += 1
        
        print(f"\n✅ Streaming successful ({chunk_count} chunks received)")
        return True
    except Exception as e:
        print(f"\n❌ Streaming failed: {e}")
        return False

def test_system_info():
    """Test 7: System information"""
    print("\n📊 Getting system information...")
    manager = OllamaManager()
    
    info = manager.get_system_info()
    if info['available']:
        print(f"✅ System Info Retrieved:")
        print(f"   Host: {info['host']}")
        print(f"   Models Available: {len(info['models'])}")
        for model in info['models']:
            print(f"      - {model['name']} ({model['size_gb']} GB)")
        return True
    else:
        print("❌ Could not retrieve system info because Ollama is not available.")
        return False

def main():
    """Run all tests and print a summary"""
    print("=" * 60)
    print("EvaluaLite - Ollama Integration Tests")
    print("=" * 60)
    
    # List of test functions to run
    tests = [
        test_connection,
        test_model_listing,
        test_model_download, # This ensures models are present for subsequent tests
        test_simple_generation,
        test_chat_completion,
        test_streaming,
        test_system_info
    ]
    
    results = []
    for i, test in enumerate(tests):
        # A short delay can make the output more readable
        if i > 0: time.sleep(1)

        try:
            result = test()
            results.append(result)
        except Exception as e:
            # Print detailed error information if a test crashes
            print(f"❌ Test '{test.__name__}' failed with an unexpected exception: {e}")
            import traceback
            traceback.print_exc()
            results.append(False)
    
    print("\n" + "=" * 60)
    passed_count = sum(1 for r in results if r)
    print(f"Test Results: {passed_count}/{len(results)} passed")
    print("=" * 60)
    
    # Exit with a status code indicating success or failure
    return all(results)

if __name__ == '__main__':
    # To run this script: python tests/test_ollama.py
    success = main()
    sys.exit(0 if success else 1)
