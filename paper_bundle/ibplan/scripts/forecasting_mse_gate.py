"""
Hard validation gate for forecasting MSE evaluation.

This module provides decorators and validators that ENSURE forecasting
evaluation uses correct targets (y_true from dataset, not x[:, -pred_len:]).
"""
import functools
import torch
import sys
import traceback


class ForecastingMSEError(Exception):
    """Raised when forecasting MSE is computed with incorrect targets."""
    pass


def validate_mse_targets_strict(pred_original, pred_compressed, y_true, x,
                                 label_len=48, pred_len=96, check_x_slice=False):
    """
    Strict validation that forecasting targets are correct.

    Args:
        pred_original: Oracle prediction on original input
        pred_compressed: Oracle prediction on compressed input
        y_true: True forecasting targets (future values)
        x: Original input
        label_len: Label length for decoder
        pred_len: Prediction length
        check_x_slice: If True, also verify that x[:, -pred_len:] is NOT being used

    Raises:
        ForecastingMSEError: If targets are incorrect
    """
    errors = []

    # Check that y_true is provided
    if y_true is None:
        raise ForecastingMSEError(
            "CRITICAL: y_true is None! Cannot compute forecasting MSE without "
            "ground truth targets from the dataset."
        )

    # Check shapes first (before other operations that assume correct shapes)
    if pred_original.shape != y_true.shape:
        errors.append(
            f"Shape mismatch: pred_original {pred_original.shape} != y_true {y_true.shape}"
        )
        if errors:
            raise ForecastingMSEError("\n".join(errors))

    # Check that y_true is not just x[:, -pred_len:]
    y_flat = y_true.flatten()
    x_tail_flat = x[:, -pred_len:, :].flatten()

    if torch.allclose(y_flat, x_tail_flat, rtol=1e-3, atol=1e-5):
        raise ForecastingMSEError(
            "CRITICAL BUG: y_true is identical to x[:, -pred_len:, :]!\n"
            "You are comparing predictions to the PAST instead of the FUTURE!\n"
            f"y_true shape: {y_true.shape}, x[:, -{pred_len}:] shape: {x[:, -pred_len:, :].shape}\n"
            "This bug makes forecasting evaluation meaningless.\n"
            "Fix: Use y[:, label_len:label_len+pred_len, :] from dataset as target."
        )

    # Additional check: correlation should be low for real forecasting
    if len(y_flat) > 1000:
        sample_size = min(10000, len(y_flat))
        idx = torch.randperm(len(y_flat))[:sample_size]
        corr = torch.corrcoef(torch.stack([y_flat[idx], x_tail_flat[idx]]))[0, 1]
        if corr > 0.95:
            errors.append(
                f"WARNING: Very high correlation (corr={corr:.3f}) between y_true and "
                f"x[:, -pred_len:]. This suggests y_true might be the PAST, not the FUTURE."
            )

    if errors:
        error_msg = "Forecasting MSE validation errors:\n" + "\n".join(f"  - {e}" for e in errors)
        raise ForecastingMSEError(error_msg)

    return True


def requires_forecasting_targets(label_len=48, pred_len=96):
    """
    Decorator that validates a function uses correct forecasting targets.

    Usage:
        @requires_forecasting_targets(label_len=48, pred_len=96)
        def evaluate_forecasting(oracle, codec, dataset):
            ...
            # If we try to use x[:, -pred_len:] as target, the decorator will catch it

    The decorated function must have these keyword arguments:
        - y_true: The forecasting targets (future values)
        - x: The input sequence
        - pred_original: Oracle prediction on original input
        - pred_compressed: Oracle prediction on compressed input (optional)
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # Try to extract the required parameters
            # Check if they're in kwargs
            y_true = kwargs.get('y_true')
            x = kwargs.get('x')
            pred_original = kwargs.get('pred_original')
            pred_compressed = kwargs.get('pred_compressed')

            # If not in kwargs, try to infer from function signature
            import inspect
            sig = inspect.signature(func)
            bound_args = sig.bind(*args, **kwargs)
            bound_args.apply_defaults()

            if y_true is None:
                y_true = bound_args.arguments.get('y_true')
            if x is None:
                x = bound_args.arguments.get('x')
            if pred_original is None:
                pred_original = bound_args.arguments.get('pred_original')
            if pred_compressed is None:
                pred_compressed = bound_args.arguments.get('pred_compressed')

            # Validate if we have the required parameters
            if y_true is not None and x is not None and pred_original is not None:
                try:
                    validate_mse_targets_strict(
                        pred_original=pred_original,
                        pred_compressed=pred_compressed,
                        y_true=y_true,
                        x=x,
                        label_len=label_len,
                        pred_len=pred_len
                    )
                except ForecastingMSEError as e:
                    # Add context about which function failed
                    raise ForecastingMSEError(
                        f"Validation failed in {func.__name__}:\n{str(e)}"
                    ) from e

            return func(*args, **kwargs)

        return wrapper

    return decorator


def enforce_y_true_provided(func):
    """
    Decorator that ensures y_true is provided to a function.

    This prevents the common bug of comparing predictions to x[:, -pred_len:].
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        import inspect
        sig = inspect.signature(func)
        bound_args = sig.bind(*args, **kwargs)
        bound_args.apply_defaults()

        y_true = bound_args.arguments.get('y_true')
        if y_true is None:
            raise ForecastingMSEError(
                f"Function {func.__name__} requires y_true parameter, but it was not provided.\n"
                "This is required to ensure forecasting MSE is computed against future values, "
                "not past values (x[:, -pred_len:])."
            )

        return func(*args, **kwargs)

    return wrapper


# Standalone gate function for use in scripts
def forecasting_mse_gate(pred_original, pred_compressed, y_true, x,
                        label_len=48, pred_len=96, context=""):
    """
    Hard gate for forecasting MSE calculation.

    Call this before computing MSE to ensure targets are correct.

    Args:
        pred_original: Oracle prediction on original input
        pred_compressed: Oracle prediction on compressed input
        y_true: True forecasting targets (MUST be provided)
        x: Original input
        label_len: Label length
        pred_len: Prediction length
        context: Additional context for error messages (e.g., function name)

    Raises:
        ForecastingMSEError: If targets are incorrect

    Example:
        forecasting_mse_gate(pred_orig, pred_comp, y_true, x, 48, 96, "my_eval_function")
        original_mse = F.mse_loss(pred_orig, y_true)
        compressed_mse = F.mse_loss(pred_comp, y_true)
    """
    validate_mse_targets_strict(
        pred_original, pred_compressed, y_true, x, label_len, pred_len
    )
    print(f"✓ Forecasting MSE gate passed: {context}")
    return True


if __name__ == "__main__":
    # Self-test
    print("Testing forecasting MSE gate...")
    B, T, C = 4, 96, 7

    # Test 1: Correct usage (should pass)
    x = torch.randn(B, 96, C)
    y_true = torch.randn(B, 96, C)  # Future values (different from x)
    pred_orig = torch.randn(B, 96, C)
    pred_comp = torch.randn(B, 96, C)

    try:
        forecasting_mse_gate(pred_orig, pred_comp, y_true, x, context="Test 1: Correct usage")
        print("✓ Test 1 PASSED: Correct targets accepted")
    except ForecastingMSEError as e:
        print(f"✗ Test 1 FAILED: {e}")
        sys.exit(1)

    # Test 2: Wrong usage (y_true == x[:, -pred_len:]) (should fail)
    x_bug = torch.randn(B, 96, C)
    y_true_bug = x_bug[:, -96:, :]  # BUG: using past as target
    pred_orig_bug = torch.randn(B, 96, C)
    pred_comp_bug = torch.randn(B, 96, C)

    try:
        forecasting_mse_gate(pred_orig_bug, pred_comp_bug, y_true_bug, x_bug, context="Test 2: Wrong usage")
        print("✗ Test 2 FAILED: Should have caught the bug!")
        sys.exit(1)
    except ForecastingMSEError as e:
        print(f"✓ Test 2 PASSED: Bug caught - {str(e)[:100]}...")

    # Test 3: Missing y_true (should fail)
    try:
        forecasting_mse_gate(pred_orig, pred_comp, None, x, context="Test 3: Missing y_true")
        print("✗ Test 3 FAILED: Should have caught missing y_true!")
        sys.exit(1)
    except ForecastingMSEError as e:
        print(f"✓ Test 3 PASSED: Missing y_true caught - {str(e)[:100]}...")

    print("\n✓ All gate self-tests passed!")
