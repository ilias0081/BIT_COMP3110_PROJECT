#include <algorithm>
#include <string>
#include <vector>

using std::string;
using std::vector;

int price_sampler_order(int item_price_cents, const vector<string>& varieties)
{
    vector<string> labels;
    vector<int> quantities;

    for (const string& variety : varieties)
    {
        const auto label = std::find(labels.begin(), labels.end(), variety);
        if (label == labels.end())
        {
            labels.push_back(variety);
            quantities.push_back(1);
        }
        else
        {
            quantities[label - labels.begin()]++;
        }
    }

    const int price_percent[] = {100, 95, 85, 70};
    long long weighted_items = 0;
    auto remaining = varieties.size();

    while (remaining > 0)
    {
        int pack_size = 0;
        for (int& quantity : quantities)
        {
            if (quantity > 0)
            {
                quantity--;
                remaining--;
                pack_size++;
                if (pack_size == 4)
                    break;
            }
        }
        weighted_items += pack_size
            * price_percent[pack_size - 1];
    }
    return static_cast<int>(item_price_cents * weighted_items / 100);
}
