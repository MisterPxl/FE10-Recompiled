/* fn_8011A804: matched in our reconstruction of revision 0 (unit text_80112B08), absent from the public
 * project. Extracted by tools/public_base/public_base_export.py with the declarations it needs; checked with
 * tools/check_func.py against both revisions. */
extern int fn_8011A804(void *, void *, void *);
static inline int CompareSortSlots(const unsigned char* left, const unsigned char* right, const unsigned char* lhs, const unsigned char* rhs) {
    unsigned int rightDisabled = (rhs[5] >> 1) & 1;
    unsigned int rightKey = rightDisabled ? 0 : right[0x1e];
    unsigned int leftDisabled = (lhs[5] >> 1) & 1;
    unsigned int leftKey = leftDisabled ? 0 : left[0x1e];

    if (leftKey != rightKey) {
        rightKey = rightDisabled ? 0 : right[0x1e];
        leftKey = leftDisabled ? 0 : left[0x1e];
        return (leftKey - rightKey) >> 31;
    }
    return left[0x1c] < right[0x1c];
}

int fn_8011A804(void* context, void* leftEntry, void* rightEntry) {
    const unsigned char* const* leftSlot = (const unsigned char* const*)leftEntry;
    const unsigned char* const* rightSlot = (const unsigned char* const*)rightEntry;
    const unsigned char* right;
    const unsigned char* left;
    const unsigned char* lhs = (const unsigned char*)leftEntry;
    const unsigned char* rhs = (const unsigned char*)rightEntry;
    unsigned int leftGroup;
    unsigned int rightGroup;
    unsigned int flags;

    right = *rightSlot;
    if (!right) return 1;
    left = *leftSlot;
    if (!left) return 0;
    leftGroup = lhs[4];
    if (leftGroup == 0) {
        flags = lhs[5];
        if (flags & 1) {
            unsigned int rightFlags = rhs[5];
            if (rightFlags & 1) return CompareSortSlots(left, right, lhs, rhs);
            return 1;
        }
        if (rhs[4] == 0) return CompareSortSlots(left, right, lhs, rhs);
        return 1;
    }
    rightGroup = rhs[4];
    if (rightGroup == 0) return 0;
    if (leftGroup == 1) {
        flags = lhs[5];
        if (flags & 1) {
            unsigned int rightFlags = rhs[5];
            if (rightFlags & 1) return CompareSortSlots(left, right, lhs, rhs);
            return 1;
        }
        if (rightGroup == 1) return CompareSortSlots(left, right, lhs, rhs);
        return 1;
    }
    if (rightGroup == 1) return 0;
    return CompareSortSlots(left, right, lhs, rhs);
}
