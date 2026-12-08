#include <array>
#include <cassert>
#include <cstddef>
#include <cstdio>
#include <cstring>

#include "array_runtime.h"
#include "game/rH_80112B48/unit.h"
#include "unit_side_list.h"

constexpr unsigned unitCount = 254;
constexpr unsigned sideCount = 11;
constexpr unsigned inventoryCount = 7;
constexpr unsigned char fill = 0xA5;
static_assert(sizeof(Unit) == 0x468);
static_assert(sizeof(Inv) == 0x30 && offsetof(Inv, uses) == 8);
static_assert(sizeof(Fe10UnitSide) == 0x18);

template <typename Element, unsigned count>
struct Fixture {
    alignas(Element) std::array<unsigned char, 16> before;
    alignas(Element) std::array<unsigned char, FE10_ARRAY_HEADER_SIZE + count * sizeof(Element)> block;
    std::array<unsigned char, 16> after;
};

static Fixture<Unit, unitCount> units;
static Fixture<Fe10UnitSide, sideCount> sides;
static unsigned allocations;
static Unit* destroyingUnit;
static unsigned remainingEntries;
static char skillId[] = "SID_TEST";
static unsigned char skillRecord;
Unit* lbl_804CB810;
Fe10UnitSide* lbl_804CB814;
struct BUnit;

extern "C" {
unsigned char lbl_80379438[16];
void* lbl_804CA4D8 = skillId;
void fn_8012CB70();
void fn_8012CBF0();
BUnit* fn_8002E1EC(BUnit*, int);
int* __real_fn_80111C24(void*, int);

int* __wrap_fn_80111C24(void* entry, int flag)
{
    assert(destroyingUnit && remainingEntries > 0 && flag == -1);
    --remainingEntries;
    assert(entry == &destroyingUnit->inv[remainingEntries]);
    return __real_fn_80111C24(entry, flag);
}

void* fn_80076F54(const char* id)
{
    assert(id == skillId);
    return &skillRecord;
}

void* fn_800791B0(unsigned size)
{
    ++allocations;
    if (allocations == 1) {
        assert(size == units.block.size());
        return units.block.data();
    }
    assert(allocations == 2 && size == sides.block.size());
    return sides.block.data();
}
}

template <typename Element, unsigned count>
static void checkHeader(const Fixture<Element, count>& fixture, const Element* elements)
{
    assert(reinterpret_cast<const unsigned char*>(elements) == fixture.block.data() + FE10_ARRAY_HEADER_SIZE);
    unsigned int header[2];
    std::memcpy(header, fixture.block.data(), sizeof header);
    assert(header[0] == sizeof(Element) && header[1] == count);
    for (auto byte : fixture.before) assert(byte == fill);
    for (auto byte : fixture.after) assert(byte == fill);
    for (unsigned i = sizeof header; i < FE10_ARRAY_HEADER_SIZE; ++i)
        assert(fixture.block[i] == fill);
}

static void checkInventory(const Inv& entry)
{
    std::array<unsigned char, sizeof(Inv)> expected;
    expected.fill(fill);
    // The slot initializer clears the item pointer, uses, flags and first name byte.
    for (size_t byte = 0; byte <= offsetof(Inv, uses) + 2; ++byte) expected[byte] = 0;
    // Four signed item stats, the default RGBA color and the trailing marker.
    constexpr unsigned char defaults[] = {0, 0, 0, 0, 0x80, 0x80, 0x80, 0xFF, 0xFF};
    std::memcpy(expected.data() + offsetof(Inv, uses) + 2 + 0x18, defaults, sizeof defaults);
    assert(entry.item == nullptr && entry.uses == 0);
    assert(std::memcmp(&entry, expected.data(), expected.size()) == 0);
}

static void checkUnitReset()
{
    constexpr unsigned factionIndex = 4;
    constexpr size_t skillStride = 8;
    for (unsigned index = 0; index < unitCount; ++index) {
        Unit& unit = lbl_804CB810[index];
        unit.padFC = 0;
        std::memset(unit.inv, fill, sizeof(unit.inv));
        for (size_t offset = 0; offset < sizeof(unit.skills); offset += skillStride)
            std::memset(unit.skills + offset, fill, sizeof(unsigned int));
    }

    fn_8012CBF0();

    const Fe10UnitSide& faction = lbl_804CB814[factionIndex];
    assert(faction.head == UnitGet(1) && faction.tail == UnitGet(unitCount));
    for (unsigned index = 0; index < sideCount; ++index) {
        const auto& side = lbl_804CB814[index];
        assert(side.idx == index);
        if (index != factionIndex)
            assert(side.head == nullptr && side.tail == nullptr);
    }
    for (unsigned id = 1; id <= unitCount; ++id) {
        const Unit& unit = *UnitGet(id);
        assert(unit.padFC == id);
        assert(unit.team == reinterpret_cast<const unsigned char*>(&faction));
        assert(unit.prev == UnitGet(id - 1));
        assert(unit.next == (id < unitCount ? UnitGet(id + 1) : nullptr));
        assert(unit.u390[0] == factionIndex);
        for (size_t offset = 0; offset < sizeof(unit.skills); offset += skillStride) {
            constexpr unsigned char emptySkill[] = {0, 0, 0, 0, 2, 0, fill, fill};
            assert(std::memcmp(unit.skills + offset, emptySkill, sizeof emptySkill) == 0);
        }
        for (const Inv& entry : unit.inv)
            checkInventory(entry);
    }
    checkHeader(units, lbl_804CB810);
    checkHeader(sides, lbl_804CB814);
    std::printf("Unit reset: IDs 1 to %u, faction %u links and %u inventory entries verified.\n",
                unitCount, factionIndex, unitCount * inventoryCount);
}

static void checkUnitDestruction(Unit& unit)
{
    std::array<unsigned char, sizeof(Unit)> snapshot;
    std::memcpy(snapshot.data(), &unit, snapshot.size());
    std::memset(unit.inv, fill, sizeof(unit.inv));

    destroyingUnit = &unit;
    remainingEntries = inventoryCount;
    auto* base = reinterpret_cast<BUnit*>(&unit);
    assert(fn_8002E1EC(base, -1) == base);
    assert(remainingEntries == 0);
    destroyingUnit = nullptr;

    for (const Inv& entry : unit.inv) checkInventory(entry);
    constexpr size_t inventoryBegin = offsetof(Unit, inv);
    constexpr size_t inventoryEnd = inventoryBegin + sizeof(unit.inv);
    const auto* bytes = reinterpret_cast<const unsigned char*>(&unit);
    assert(std::memcmp(bytes, snapshot.data(), inventoryBegin) == 0);
    assert(std::memcmp(bytes + inventoryEnd, snapshot.data() + inventoryEnd,
                       snapshot.size() - inventoryEnd) == 0);
}

static std::array<unsigned, 4> elements;
static unsigned constructed;
static unsigned destroyed;

static void construct(void* element, int flag)
{
    assert(flag == 1 && element == &elements[constructed]);
    if (constructed == 2)
        throw 42;
    ++constructed;
}

static void destroy(void* element, int flag)
{
    assert(flag == -1 && destroyed < 2 && element == &elements[1 - destroyed]);
    ++destroyed;
}

int main()
{
    std::memset(&units, fill, sizeof units);
    std::memset(&sides, fill, sizeof sides);
    fn_8012CB70();
    checkHeader(units, lbl_804CB810);
    checkHeader(sides, lbl_804CB814);
    for (size_t offset = FE10_ARRAY_HEADER_SIZE; offset < sides.block.size(); ++offset)
        assert(sides.block[offset] == fill);

    for (unsigned index = 0; index < unitCount; ++index) {
        const Unit& unit = *UnitGet(index + 1);
        assert(&unit == &lbl_804CB810[index]);
        assert(unit.bitset2ECVtable == lbl_80379438);
        for (auto table : unit.supportBitsetVtables) assert(table == lbl_80379438);
        for (auto value : unit.support382) assert(value == 0);
        assert(unit.support38E == 0 && unit.support38F == 0);
        assert(unit.p3C4 == nullptr && unit.b3C8 == 0);
        for (unsigned slot = 0; slot < 18; ++slot) {
            const auto* skill = unit.skills + slot * 8;
            constexpr unsigned char emptySkill[] = {0, 0, 0, 0, 2, 0, fill, fill};
            assert(std::memcmp(skill, emptySkill, sizeof emptySkill) == 0);
        }
        static_assert(sizeof(unit.inv) == inventoryCount * sizeof(Inv));
        for (const Inv& entry : unit.inv) checkInventory(entry);
    }
    fn_8012CB70();
    assert(allocations == 2);
    checkUnitReset();

    for (unsigned index = 0; index < unitCount; ++index)
        checkUnitDestruction(*UnitGet(index + 1));
    fn_8028C0D0(nullptr, nullptr, sizeof(Inv), 0);
    checkHeader(units, lbl_804CB810);

    assert(fn_8028BE18(nullptr, nullptr, nullptr, sizeof(unsigned), 1) == nullptr);
    fn_8028BFD8(nullptr, nullptr, nullptr, sizeof(unsigned), 0);
    try {
        fn_8028BFD8(elements.data(), reinterpret_cast<void*>(construct),
                    reinterpret_cast<void*>(destroy), sizeof(elements[0]), elements.size());
        assert(false);
    } catch (int error) {
        assert(error == 42 && constructed == 2 && destroyed == 2);
    }
    std::printf("%u units, %u inventory entries, %u sides; array header and rollback verified.\n",
                unitCount, unitCount * inventoryCount, sideCount);
    std::printf("Unit destructor: %u inventories, seven entries in order 7 to 1, stride %#zx.\n",
                unitCount, sizeof(Inv));
}
