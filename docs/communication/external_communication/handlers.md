## Handlers

A **handler** defines how the receiver node processes and merges incoming data into its own attribute.

```python
handler_template = HandlerTemplate(
    handler_name: str,               # Unique identifier for this handler
    self_attr: str,                  # The receiver's attribute to be updated
    handler: DynamicFunction,        # The function that computes the new merged value
    from_module_type: str = None,    # Restricts allowed sender classes ('*' = any sender)
    accepted_info_type: Union[str, type] = None, # Validates the incoming data type; reject if not matching
    auxiliary_attrs: List[str] = None, # Extra module attributes needed by the handler
)
```

- Every module also carries a default **general-enquire** handler for read-only input-enquire requests on all its attributes.

---

## `DynamicFunction`

Handlers, preprocessors, and postprocessors are formulated as `DynamicFunction`. It lets users write a function as a string and have it compiled into a real Python function. 

```python
DynamicFunction(code = "result = math.sqrt(bound_attr)", dependencies = [('math', 'math')])
```

### String code

Inside the string, the following variables are always available:

| name | meaning |
|---|---|
| `bound_attr` | the value of the `self_attr` |
| `request` | the inbound request object (`request.info` is the payload) |
| `aux_attrs` | extra attributes the node possessing the `DynamicFunction` must provide to complete the calculation |
| `result` | the calculated value used to update the `self_attr` |

The compiled function will automatically return (`results`, `request`). Please specify the `request.feedback` during the string code if you want to send feedback information after processing. 

### Dependencies

The dependencies argument is a list of external modules, classes, or functions that the code string needs for running. Because the code is executed dynamically, it does not have access to your script's regular imports (like `import numpy as np`). By passing them in dependencies, you inject them into the function's global namespace. It shares the same args with `template.dep_manager.register()`. See guidance in [Module](../../module/module.md)